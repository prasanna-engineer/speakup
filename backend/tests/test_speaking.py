"""
Tests for read-aloud and the AI conversation partner.
The AI is replaced with fakes (monkeypatch), so no real AI calls happen.
"""

import pytest

from app import ai
from app.config import settings
from app.routers.speaking import MAX_USER_TURNS
from app.schemas import ConversationFeedback, Correction
from tests.conftest import register

FAKE_FEEDBACK = ConversationFeedback(
    summary="Nice job ordering!",
    goal_achieved=True,
    strengths=["Polite requests"],
    corrections=[Correction(original="I want coffee", better="Could I have a coffee, please?", explanation="More polite.")],
    useful_phrases=["Could I have the bill, please?"],
    grammar_score=4,
    vocabulary_score=3,
    fluency_score=3,
)


@pytest.fixture
def fake_ai(monkeypatch):
    """Turn the AI 'on' and replace it with fakes. Returns a list of the histories it received."""
    calls = []

    def fake_reply(scenario, history, level):
        calls.append(history)
        return f"Reply {len(calls)}"

    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    monkeypatch.setattr(ai, "reply_in_role", fake_reply)
    monkeypatch.setattr(ai, "conversation_feedback", lambda scenario, history, level: FAKE_FEEDBACK)
    return calls


# ---------- Read aloud ----------

def test_read_aloud_attempt_and_best_score(client, headers):
    sentences = client.get("/api/v1/speaking/sentences", headers=headers).json()
    assert sentences[0]["best_score"] is None
    sid = sentences[0]["id"]

    first = client.post(f"/api/v1/speaking/sentences/{sid}/attempt", json={"transcript": "I think this is the turd time"}, headers=headers).json()
    assert first["score"] == 86  # 6 of 7 words
    assert first["words"][5] == {"word": "third", "status": "wrong", "heard": "turd"}

    client.post(f"/api/v1/speaking/sentences/{sid}/attempt", json={"transcript": "I think this is the third time"}, headers=headers)
    worse = client.post(f"/api/v1/speaking/sentences/{sid}/attempt", json={"transcript": "I think"}, headers=headers).json()
    assert worse["best_score"] == 100  # Best stays 100 even after a worse try

    assert client.get("/api/v1/speaking/sentences", headers=headers).json()[0]["best_score"] == 100


# ---------- Conversations ----------

def start(client, headers):
    res = client.post("/api/v1/speaking/conversations", json={"scenario_slug": "cafe-order"}, headers=headers)
    assert res.status_code == 201
    return res.json()


def test_scenarios_list(client, headers):
    scenarios = client.get("/api/v1/speaking/scenarios", headers=headers).json()
    assert [s["slug"] for s in scenarios] == ["cafe-order"]
    assert "opening_line" not in scenarios[0]  # The browser gets it as the first message instead


def test_start_needs_ai_configured(client, headers, monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "")
    res = client.post("/api/v1/speaking/conversations", json={"scenario_slug": "cafe-order"}, headers=headers)
    assert res.status_code == 503


def test_conversation_flow(client, headers, fake_ai):
    conv = start(client, headers)
    assert conv["messages"] == [{"role": "assistant", "content": "Hi! What can I get you?"}]
    assert conv["turns_left"] == MAX_USER_TURNS

    res = client.post(f"/api/v1/speaking/conversations/{conv['id']}/messages", json={"content": " A coffee please "}, headers=headers).json()
    assert res["messages"][-2:] == [
        {"role": "user", "content": "A coffee please"},  # Trimmed
        {"role": "assistant", "content": "Reply 1"},
    ]
    assert res["turns_left"] == MAX_USER_TURNS - 1
    # The AI saw the whole history, ending with the new message.
    assert fake_ai[0] == [("assistant", "Hi! What can I get you?"), ("user", "A coffee please")]

    done = client.post(f"/api/v1/speaking/conversations/{conv['id']}/finish", headers=headers).json()
    assert done["finished"] is True
    assert done["feedback"]["summary"] == "Nice job ordering!"
    assert done["feedback"]["corrections"][0]["better"] == "Could I have a coffee, please?"

    # Reloading shows the saved feedback; no more messages allowed.
    again = client.get(f"/api/v1/speaking/conversations/{conv['id']}", headers=headers).json()
    assert again["feedback"] == done["feedback"]
    blocked = client.post(f"/api/v1/speaking/conversations/{conv['id']}/messages", json={"content": "Hi"}, headers=headers)
    assert blocked.status_code == 409


def test_cannot_finish_before_speaking(client, headers, fake_ai):
    conv = start(client, headers)
    assert client.post(f"/api/v1/speaking/conversations/{conv['id']}/finish", headers=headers).status_code == 400


def test_other_users_cannot_see_my_conversation(client, headers, fake_ai):
    conv = start(client, headers)
    other = register(client, email="bob@example.com")
    assert client.get(f"/api/v1/speaking/conversations/{conv['id']}", headers=other).status_code == 404
    res = client.post(f"/api/v1/speaking/conversations/{conv['id']}/messages", json={"content": "Hi"}, headers=other)
    assert res.status_code == 404


def test_ai_error_saves_nothing(client, headers, monkeypatch):
    def broken(scenario, history, level):
        raise ai.AIError("The AI is busy right now.")

    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    monkeypatch.setattr(ai, "reply_in_role", broken)
    conv = start(client, headers)

    res = client.post(f"/api/v1/speaking/conversations/{conv['id']}/messages", json={"content": "Hello"}, headers=headers)
    assert res.status_code == 502
    after = client.get(f"/api/v1/speaking/conversations/{conv['id']}", headers=headers).json()
    assert len(after["messages"]) == 1  # Only the opening line; the learner can just resend


def test_turn_limit(client, headers, fake_ai):
    conv = start(client, headers)
    url = f"/api/v1/speaking/conversations/{conv['id']}/messages"
    for _ in range(MAX_USER_TURNS):
        assert client.post(url, json={"content": "Hi"}, headers=headers).status_code == 200
    assert client.post(url, json={"content": "One more"}, headers=headers).status_code == 409


# ---------- Inside ai.py (the network call itself is faked) ----------

class FakeScenario:
    title = "Ordering at a café"
    user_role = "a customer"
    goal = "Order a coffee."


def test_feedback_scores_are_kept_between_1_and_5(monkeypatch):
    out_of_range = FAKE_FEEDBACK.model_copy(update={"vocabulary_score": 9, "fluency_score": 0})

    class FakeResponse:
        parsed_output = out_of_range
        stop_reason = "end_turn"

    sent = {}

    def fake_send(request, structured):
        sent.update(request)
        return FakeResponse()

    monkeypatch.setattr(ai, "_send", fake_send)
    fb = ai.conversation_feedback(FakeScenario(), [("assistant", "Hi!"), ("user", "Coffee")], level="A1")

    assert (fb.grammar_score, fb.vocabulary_score, fb.fluency_score) == (4, 5, 1)
    # The conversation was sent as a script inside <conversation> tags.
    assert "Partner: Hi!\nLearner: Coffee" in sent["messages"][0]["content"]


# ---------- The prompt builder (no AI call) ----------

def test_history_starts_with_user_message_for_the_api():
    msgs = ai._history_as_messages("Hi! What can I get you?", [("assistant", "Hi! What can I get you?"), ("user", "Tea")])
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]
    assert msgs[1]["content"] == "Hi! What can I get you?"
