"""
Tests for the AI tutor agent.

We replace ai._send (the ONE function that talks to Claude) with a fake that
plays back a script of answers. Everything else is real: the agent loop, the
tools, the database, and the API endpoints.
"""

import json

import pytest

from app import ai
from app.config import settings
from app.routers.tutor import MAX_MESSAGES_PER_CHAT
from tests.conftest import TestSession, register


# ---------- A tiny fake of the SDK's response objects ----------

class Block:
    """Looks like an SDK content block: has .type, attributes, and model_dump()."""

    def __init__(self, **fields):
        self.__dict__.update(fields)

    def model_dump(self, mode=None, exclude_none=False):
        return dict(self.__dict__)


class Response:
    def __init__(self, stop_reason, *blocks):
        self.stop_reason = stop_reason
        self.content = list(blocks)


def thinking():
    return Block(type="thinking", thinking="", signature="sig-123")


def tool_call(id_, name, **inputs):
    return Block(type="tool_use", id=id_, name=name, input=inputs)


def text(t):
    return Block(type="text", text=t)


@pytest.fixture
def fake_claude(monkeypatch):
    """
    Returns a helper: fake_claude(response1, response2, ...) sets the script.
    Every request sent is recorded in fake_claude.requests.
    """
    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    script = []
    requests = []

    def fake_send(request, structured):
        # Deep-copy what was sent, so later changes can't affect what we recorded.
        requests.append(json.loads(json.dumps(request)))
        return script.pop(0)

    monkeypatch.setattr(ai, "_send", fake_send)

    def set_script(*responses):
        script.extend(responses)

    set_script.requests = requests
    return set_script


# ---------- The agent loop, end to end ----------

def test_tutor_uses_tools_then_answers(client, headers, fake_claude):
    fake_claude(
        # Step 1: Claude thinks, then asks to search for travel words.
        Response("tool_use", thinking(), tool_call("t1", "find_words", topic="travel", level=None, only_new=True)),
        # Step 2: having seen the ids, it adds two of them.
        Response("tool_use", tool_call("t2", "add_words_to_deck", word_ids=[1, 2])),
        # Step 3: final answer.
        Response("end_turn", thinking(), text("I added **word0** and **word1**. [Review them](/review)!")),
    )

    res = client.post("/api/v1/tutor/messages", json={"content": "Add 2 travel words please"}, headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["messages"] == [
        {"role": "user", "content": "Add 2 travel words please", "tools_used": []},
        {"role": "assistant", "content": "I added **word0** and **word1**. [Review them](/review)!",
         "tools_used": ["find_words", "add_words_to_deck"]},
    ]
    assert data["messages_left"] == MAX_MESSAGES_PER_CHAT - 1

    # The tool really changed the database: 2 words are now in the deck.
    stats = client.get("/api/v1/vocabulary/stats", headers=headers).json()
    assert stats["learning"] == 2

    reqs = fake_claude.requests
    assert len(reqs) == 3
    # The first message tells the tutor who it's talking to.
    assert reqs[0]["messages"][0]["content"].startswith("<learner>Name: Amy. Level (CEFR): A1.</learner>")
    # Step 2's request contains the tool RESULT for step 1's request, matched by id.
    result_msg = reqs[1]["messages"][-1]
    assert result_msg["role"] == "user"
    assert result_msg["content"][0]["tool_use_id"] == "t1"
    found = json.loads(result_msg["content"][0]["content"])
    assert [w["word"] for w in found["words"]][:2] == ["word0", "word1"]
    # Tools stay switched on until the last allowed step.
    assert all(r["tool_choice"] == {"type": "auto"} for r in reqs)


def test_history_is_append_only_across_turns(client, headers, fake_claude):
    fake_claude(
        Response("tool_use", thinking(), tool_call("t1", "get_my_progress")),
        Response("end_turn", thinking(), text("You have 0 words. Let's start!")),
        Response("end_turn", thinking(), text("Sure!")),
    )
    client.post("/api/v1/tutor/messages", json={"content": "How am I doing?"}, headers=headers)
    client.post("/api/v1/tutor/messages", json={"content": "Thanks"}, headers=headers)

    first_turn_final, second_turn = fake_claude.requests[1], fake_claude.requests[2]
    # Everything from turn 1 (including thinking blocks and tool calls) is sent back
    # UNCHANGED at the start of turn 2, then the answer and the new message are added.
    turn1_history = first_turn_final["messages"]
    assert second_turn["messages"][: len(turn1_history)] == turn1_history
    assert second_turn["messages"][len(turn1_history)]["content"][0]["type"] == "thinking"
    assert second_turn["messages"][-1] == {"role": "user", "content": "Thanks"}  # No <learner> after the first message
    # The system prompt and tools never change between requests.
    assert first_turn_final["system"] == second_turn["system"]
    assert first_turn_final["tools"] == second_turn["tools"]


def test_step_limit_forces_an_answer(client, headers, fake_claude):
    # Claude keeps asking for tools... until tools are switched off on the last step.
    fake_claude(
        *[Response("tool_use", tool_call(f"t{i}", "list_grammar_lessons")) for i in range(ai.MAX_TUTOR_STEPS)],
        Response("end_turn", text("Here is what I found.")),
    )
    res = client.post("/api/v1/tutor/messages", json={"content": "Which lesson?"}, headers=headers)
    assert res.status_code == 200
    assert fake_claude.requests[-1]["tool_choice"] == {"type": "none"}
    assert len(fake_claude.requests) == ai.MAX_TUTOR_STEPS + 1


def test_ai_failure_saves_nothing(client, headers, monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "anthropic")

    def broken(request, structured):
        raise ai.AIError("The AI is busy right now.")

    monkeypatch.setattr(ai, "_send", broken)
    res = client.post("/api/v1/tutor/messages", json={"content": "Hello"}, headers=headers)
    assert res.status_code == 502
    assert client.get("/api/v1/tutor/conversation", headers=headers).json()["messages"] == []


def test_tutor_needs_ai_configured(client, headers, monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "")
    res = client.post("/api/v1/tutor/messages", json={"content": "Hello"}, headers=headers)
    assert res.status_code == 503


def test_new_chat_starts_empty(client, headers, fake_claude):
    fake_claude(Response("end_turn", text("Hi!")))
    client.post("/api/v1/tutor/messages", json={"content": "Hello"}, headers=headers)
    assert len(client.get("/api/v1/tutor/conversation", headers=headers).json()["messages"]) == 2

    fresh = client.post("/api/v1/tutor/new", headers=headers).json()
    assert fresh["messages"] == []
    assert client.get("/api/v1/tutor/conversation", headers=headers).json()["messages"] == []


# ---------- The tools themselves ----------

def _user(email):
    from sqlalchemy import select

    from app.models import User

    with TestSession() as db:
        return db.scalar(select(User).where(User.email == email))


def test_tools_only_see_the_logged_in_users_data(client, headers):
    from app.tutor_tools import run_tool

    register(client, email="bob@example.com")
    amy, bob = _user("amy@example.com"), _user("bob@example.com")

    with TestSession() as db:
        out, is_error = run_tool(db, amy, "add_words_to_deck", {"word_ids": [1, 2, 3]})
        assert not is_error and json.loads(out)["added"] == ["word0", "word1", "word2"]

        amy_progress = json.loads(run_tool(db, amy, "get_my_progress", {})[0])
        bob_progress = json.loads(run_tool(db, bob, "get_my_progress", {})[0])
    assert amy_progress["vocabulary"]["words_in_deck"] == 3
    assert bob_progress["vocabulary"]["words_in_deck"] == 0  # Bob can't see Amy's deck


def test_bad_tool_inputs_are_reported_back_to_claude(client, headers):
    from app.tutor_tools import MAX_WORDS_PER_ADD, run_tool

    amy = _user("amy@example.com")
    with TestSession() as db:
        out, is_error = run_tool(db, amy, "add_words_to_deck", {"word_ids": list(range(1, MAX_WORDS_PER_ADD + 2))})
        assert is_error and "At most" in out
        out, is_error = run_tool(db, amy, "delete_everything", {})
        assert is_error and "Unknown tool" in out
        out, is_error = run_tool(db, amy, "find_words", {"colour": "red"})  # Wrong input names
        assert is_error


def test_progress_tool_reports_every_area(client, headers):
    from app.tutor_tools import run_tool

    sid = client.get("/api/v1/speaking/sentences", headers=headers).json()[0]["id"]
    client.post(f"/api/v1/speaking/sentences/{sid}/attempt", json={"transcript": "I think"}, headers=headers)

    with TestSession() as db:
        progress = json.loads(run_tool(db, _user("amy@example.com"), "get_my_progress", {})[0])
    assert progress["grammar"][0]["lesson"] == "Past simple"
    assert progress["read_aloud"]["lowest_best_scores"][0]["best_score"] == 29  # 2 of 7 words
    assert progress["recent_conversations"] == []
