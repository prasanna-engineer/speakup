"""
Tests for grammar lessons, exercises and the AI checker.

The AI is never really called in tests (that would cost money and need a key).
Instead we "monkeypatch": temporarily replace ai.check_sentence with a fake.
"""

from app import ai
from app.config import settings
from app.routers.grammar import normalize
from app.schemas import Mistake, SentenceCheck


def test_normalize_ignores_case_spaces_and_curly_apostrophes():
    assert normalize("  Doesn’t   DRINK. ") == "doesn't drink"


def test_lesson_list_shows_progress(client, headers):
    lessons = client.get("/api/v1/grammar/lessons", headers=headers).json()
    assert lessons == [
        {"slug": "past-simple", "title": "Past simple", "level": "A2", "summary": "Finished actions.",
         "total_exercises": 2, "solved_exercises": 0}
    ]


def test_lesson_detail_hides_answers(client, headers):
    lesson = client.get("/api/v1/grammar/lessons/past-simple", headers=headers).json()
    assert len(lesson["exercises"]) == 2
    assert all("answer" not in ex for ex in lesson["exercises"])  # No peeking!
    assert lesson["common_mistakes"][0]["right"] == "I didn't go."


def test_unknown_lesson_is_404(client, headers):
    assert client.get("/api/v1/grammar/lessons/nope", headers=headers).status_code == 404


def test_answering_exercises_and_progress(client, headers):
    exercises = client.get("/api/v1/grammar/lessons/past-simple", headers=headers).json()["exercises"]
    choice, fill = exercises

    wrong = client.post(f"/api/v1/grammar/exercises/{choice['id']}/answer", json={"answer": "eat"}, headers=headers).json()
    assert wrong == {"correct": False, "correct_answer": "ate", "explanation": "Irregular."}

    # Any accepted alternative counts, in any case, with extra spaces.
    right = client.post(f"/api/v1/grammar/exercises/{fill['id']}/answer", json={"answer": " Did not  see "}, headers=headers).json()
    assert right["correct"] is True

    lessons = client.get("/api/v1/grammar/lessons", headers=headers).json()
    assert lessons[0]["solved_exercises"] == 1


def test_checker_says_not_configured_without_provider(client, headers, monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "")
    res = client.post("/api/v1/grammar/check", json={"sentence": "She go to school."}, headers=headers)
    assert res.status_code == 503


def test_checker_returns_ai_result(client, headers, monkeypatch):
    fake = SentenceCheck(
        is_correct=False,
        corrected_sentence="She goes to school.",
        mistakes=[Mistake(original="go", correction="goes", explanation="Add -s with she.")],
        tip="Remember: he/she/it + verb-s.",
    )
    seen = {}

    def fake_check(sentence, level):
        seen.update(sentence=sentence, level=level)
        return fake

    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    monkeypatch.setattr(ai, "check_sentence", fake_check)

    res = client.post("/api/v1/grammar/check", json={"sentence": "She go to school."}, headers=headers)
    assert res.status_code == 200
    assert res.json()["corrected_sentence"] == "She goes to school."
    assert seen == {"sentence": "She go to school.", "level": "A1"}  # New users start at A1


def test_checker_turns_ai_errors_into_friendly_502(client, headers, monkeypatch):
    def broken(sentence, level):
        raise ai.AIError("The AI checker is busy right now.")

    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    monkeypatch.setattr(ai, "check_sentence", broken)

    res = client.post("/api/v1/grammar/check", json={"sentence": "Hello there."}, headers=headers)
    assert res.status_code == 502
    assert res.json()["detail"] == "The AI checker is busy right now."


def test_checker_rate_limit(client, headers, monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    monkeypatch.setattr(ai, "check_sentence", lambda s, level: SentenceCheck(
        is_correct=True, corrected_sentence=s, mistakes=[], tip="Nice!"))

    codes = [
        client.post("/api/v1/grammar/check", json={"sentence": "I am fine."}, headers=headers).status_code
        for _ in range(21)
    ]
    assert codes[:20] == [200] * 20
    assert codes[20] == 429  # The 21st call in one hour is blocked
