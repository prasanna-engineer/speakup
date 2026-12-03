"""Tests for listening, reading, dictation, writing and the placement test (Phase 6)."""

import pytest

from app import ai
from app.config import settings
from app.routers.placement import level_from_answers, load_questions
from app.schemas import Correction, WritingFeedback


# ---------- Listening and reading ----------

def test_text_list_and_detail_hide_answers(client, headers):
    texts = client.get("/api/v1/practice/texts?kind=reading", headers=headers).json()
    assert [(t["slug"], t["question_count"], t["best_correct"]) for t in texts] == [("reading-trip", 2, None)]
    assert client.get("/api/v1/practice/texts?kind=listening", headers=headers).json() == []
    assert client.get("/api/v1/practice/texts?kind=secret", headers=headers).status_code == 422

    detail = client.get("/api/v1/practice/texts/reading-trip", headers=headers).json()
    assert all("answer" not in q for q in detail["questions"])
    # "word0" appears in the text and in our vocabulary, so it can be tapped.
    assert [w["word"] for w in detail["dictionary_words"]] == ["word0"]


def test_answers_score_and_xp_only_first_time(client, headers):
    url = "/api/v1/practice/texts/reading-trip/answers"
    first = client.post(url, json={"answers": [1, 1]}, headers=headers).json()
    assert first == {"correct": 1, "total": 2, "results": [True, False], "correct_answers": [1, 0], "xp": 3}

    second = client.post(url, json={"answers": [1, 0]}, headers=headers).json()
    assert (second["correct"], second["xp"]) == (2, 0)  # Better score, but no XP for retries

    texts = client.get("/api/v1/practice/texts?kind=reading", headers=headers).json()
    assert texts[0]["best_correct"] == 2
    assert client.post(url, json={"answers": [1]}, headers=headers).status_code == 400  # Must answer all


def test_dictation(client, headers):
    sid = client.get("/api/v1/practice/dictation", headers=headers).json()[0]
    audio = client.get(f"/api/v1/practice/dictation/{sid}/audio-text", headers=headers).json()
    assert audio["text"] == "I think this is the third time."

    res = client.post(f"/api/v1/practice/dictation/{sid}", json={"typed": "I think this is the third time"}, headers=headers).json()
    assert (res["score"], res["xp"]) == (100, 5)


# ---------- Writing ----------

FAKE_FEEDBACK = WritingFeedback(
    cefr_estimate="A2", score=7, summary="Good work!", task_achieved=True,
    strengths=["Clear order"], corrections=[Correction(original="I goes", better="I go", explanation="I + go.")],
    improved_version="I go to work at 8.", vocabulary_tips=["'commute' = travel to work"],
)


@pytest.fixture
def ai_on(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    monkeypatch.setattr(ai, "writing_feedback", lambda task, task_level, text, learner_level: FAKE_FEEDBACK)


def test_writing_needs_ai(client, headers, monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "")
    res = client.post("/api/v1/writing/prompts/my-day/submit", json={"text": "I wake up at seven and go to work."}, headers=headers)
    assert res.status_code == 503


def test_writing_submit_and_history(client, headers, ai_on):
    assert client.post("/api/v1/writing/prompts/my-day/submit", json={"text": "Too short here."}, headers=headers).status_code == 400

    text = "I wake up at seven. I goes to work by bus. In the evening I cook dinner."
    res = client.post("/api/v1/writing/prompts/my-day/submit", json={"text": text}, headers=headers).json()
    assert (res["feedback"]["score"], res["xp"], res["prompt_title"]) == (7, 15, "My day")

    history = client.get("/api/v1/writing/submissions", headers=headers).json()
    assert [h["text"] for h in history] == [text]


def test_writing_score_is_kept_between_1_and_10(monkeypatch):
    class Response:
        parsed_output = FAKE_FEEDBACK.model_copy(update={"score": 42})
        stop_reason = "end_turn"

    monkeypatch.setattr(ai, "_send", lambda request, structured: Response())
    assert ai.writing_feedback("Task", "A1", "Text", "A1").score == 10


# ---------- Placement test ----------

def answers_with(correct_per_level: dict[str, int]) -> list[int]:
    """Build an answer list that gets exactly N questions right in each level."""
    remaining = dict(correct_per_level)
    answers = []
    for q in load_questions():
        if remaining.get(q["level"], 0) > 0:
            answers.append(q["answer"])
            remaining[q["level"]] -= 1
        else:
            answers.append((q["answer"] + 1) % len(q["options"]))  # A wrong option
    return answers


@pytest.mark.parametrize("correct, expected", [
    ({}, "A1"),                                      # Nothing right → start at A1
    ({"A1": 3}, "A2"),                               # Passed A1 → A2 will challenge you
    ({"A1": 3, "A2": 2}, "B1"),
    ({"A1": 2, "A2": 1, "B1": 3}, "A2"),             # A gap at A2 stops the climb
    ({"A1": 3, "A2": 3, "B1": 3, "B2": 3}, "B2"),    # Top of this test
])
def test_level_from_answers(correct, expected):
    assert level_from_answers(load_questions(), answers_with(correct))[0] == expected


def test_placement_submit_sets_level_and_skip(client, headers):
    assert client.get("/api/v1/auth/me", headers=headers).json()["placement_done"] is False
    questions = client.get("/api/v1/placement/questions", headers=headers).json()
    assert all("answer" not in q for q in questions)

    res = client.post("/api/v1/placement/submit", json={"answers": answers_with({"A1": 3, "A2": 2})}, headers=headers).json()
    assert res["level"] == "B1"
    me = client.get("/api/v1/auth/me", headers=headers).json()
    assert (me["level"], me["placement_done"]) == ("B1", True)

    assert client.post("/api/v1/placement/submit", json={"answers": [0]}, headers=headers).status_code == 400
    assert client.post("/api/v1/placement/skip", headers=headers).json()["placement_done"] is True
