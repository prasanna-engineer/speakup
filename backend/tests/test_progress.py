"""Tests for XP, streaks, badges, the leaderboard and profile settings (Phase 5)."""

from datetime import date, timedelta

from app.gamification import current_streak, week_start
from sqlalchemy import select

from app.models import User, XpEvent
from tests.conftest import TestSession, register


def summary(client, headers):
    return client.get("/api/v1/progress/summary", headers=headers).json()


def learn_and_review(client, headers, word_id=1, quality=4):
    client.post(f"/api/v1/vocabulary/words/{word_id}/learn", headers=headers)
    return client.post(f"/api/v1/vocabulary/review/{word_id}", json={"quality": quality}, headers=headers)


def test_new_user_has_no_xp(client, headers):
    s = summary(client, headers)
    assert (s["total_xp"], s["today_xp"], s["streak"], s["daily_goal_xp"]) == (0, 0, 0, 30)
    assert all(b["earned_at"] is None for b in s["badges"])


def test_review_earns_xp_streak_and_first_badge_once(client, headers):
    learn_and_review(client, headers, quality=4)  # Remembered: +2
    learn_and_review(client, headers, word_id=2, quality=1)  # Forgot: +1

    s = summary(client, headers)
    assert (s["total_xp"], s["today_xp"], s["week_xp"], s["streak"]) == (3, 3, 3, 1)
    assert [b["key"] for b in s["new_badges"]] == ["first_steps"]
    # The second time, the badge is still earned but no longer "new".
    again = summary(client, headers)
    assert again["new_badges"] == []
    assert next(b for b in again["badges"] if b["key"] == "first_steps")["earned_at"] is not None


def test_grammar_xp_only_for_first_correct_solve(client, headers):
    ex = client.get("/api/v1/grammar/lessons/past-simple", headers=headers).json()["exercises"][0]
    for _ in range(3):
        client.post(f"/api/v1/grammar/exercises/{ex['id']}/answer", json={"answer": "ate"}, headers=headers)
    assert summary(client, headers)["total_xp"] == 5


def test_quiz_result_xp_is_capped_at_total(client, headers):
    res = client.post("/api/v1/vocabulary/quiz/result", json={"correct": 30, "total": 5}, headers=headers)
    assert res.json() == {"xp": 10}  # 5 questions × 2 XP, even if "correct" says 30


def test_streak_counts_consecutive_days(client, headers):
    """Straight against the database, with made-up dates for the real test user."""
    today = date(2026, 12, 2)

    with TestSession() as db:
        user = db.scalar(select(User).where(User.email == "amy@example.com"))
        for days_ago in [0, 1, 2, 4]:  # Today, yesterday, 2 days ago... then a gap
            db.add(XpEvent(user_id=user.id, amount=1, source="test", day=today - timedelta(days=days_ago)))
        db.commit()
        assert current_streak(db, user, today=today) == 3
        # Haven't practised yet "tomorrow" morning: yesterday's streak still counts.
        assert current_streak(db, user, today=today + timedelta(days=1)) == 3
        # Two days later without practice: streak is gone.
        assert current_streak(db, user, today=today + timedelta(days=2)) == 0


def test_week_starts_on_monday():
    assert week_start(date(2026, 12, 2)) == date(2026, 11, 30)  # Wednesday → Monday


def test_leaderboard_ranks_and_hides_people_who_opt_out(client, headers):
    learn_and_review(client, headers)  # Amy: 2 XP
    bob = register(client, email="bob@example.com")
    client.patch("/api/v1/auth/me", json={"display_name": "Bob"}, headers=bob)
    learn_and_review(client, bob, word_id=1)
    learn_and_review(client, bob, word_id=2)  # Bob: 4 XP

    board = client.get("/api/v1/progress/leaderboard", headers=headers).json()
    assert [(r["display_name"], r["xp"], r["is_me"]) for r in board["rows"]] == [("Bob", 4, False), ("Amy", 2, True)]
    assert board["my_rank"] == 2
    assert "email" not in str(board)  # Never leak emails

    client.patch("/api/v1/auth/me", json={"show_on_leaderboard": False}, headers=bob)
    board = client.get("/api/v1/progress/leaderboard", headers=headers).json()
    assert [r["display_name"] for r in board["rows"]] == ["Amy"]


def test_profile_update_and_validation(client, headers):
    res = client.patch("/api/v1/auth/me", json={"display_name": "  Amelia ", "level": "B1", "daily_goal_xp": 50}, headers=headers)
    assert res.status_code == 200
    me = res.json()
    assert (me["display_name"], me["level"], me["daily_goal_xp"]) == ("Amelia", "B1", 50)

    assert client.patch("/api/v1/auth/me", json={"level": "Z9"}, headers=headers).status_code == 422
    assert client.patch("/api/v1/auth/me", json={"daily_goal_xp": 5}, headers=headers).status_code == 422
    # Sending only one field leaves the others alone.
    assert client.patch("/api/v1/auth/me", json={"daily_goal_xp": 40}, headers=headers).json()["level"] == "B1"
