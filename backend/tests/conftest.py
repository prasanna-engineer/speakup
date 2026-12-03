"""
conftest.py — Shared setup for all tests. pytest loads this file automatically.

Tests use a temporary in-memory SQLite database instead of PostgreSQL,
so they are fast and never touch your real data.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import GrammarExercise, GrammarLesson, PracticeText, ReadAloudSentence, Scenario, Word, WritingPrompt
from app.routers.grammar import check_limiter
from app.routers.speaking import chat_limiter
from app.routers.tutor import tutor_limiter
from app.routers.writing import writing_limiter
from app.routers.auth import forgot_limiter, login_throttle, signup_limiter

# StaticPool keeps one shared connection so the in-memory database survives between calls.
engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)


# SQLite ignores foreign keys unless asked. Turn them on so "ondelete=CASCADE"
# works in tests exactly like in PostgreSQL (e.g. deleting a user deletes their data).
@event.listens_for(engine, "connect")
def _enable_foreign_keys(dbapi_connection, _record):
    dbapi_connection.execute("PRAGMA foreign_keys=ON")
TestSession = sessionmaker(bind=engine, expire_on_commit=False)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


def _add_sample_data():
    with TestSession() as db:
        db.add_all(
            Word(word=f"word{i}", meaning=f"meaning {i}", part_of_speech="noun", topic="travel")
            for i in range(5)
        )
        lesson = GrammarLesson(
            slug="past-simple", title="Past simple", level="A2", position=1,
            summary="Finished actions.", explanation="Use did + base verb.",
            examples=["I went home."],
            common_mistakes=[{"wrong": "I didn't went.", "right": "I didn't go.", "why": "Base verb after didn't."}],
        )
        lesson.exercises = [
            GrammarExercise(position=0, kind="choice", prompt="We ___ pizza.", options=["eat", "ate"], answer="ate", explanation="Irregular."),
            GrammarExercise(position=1, kind="fill", prompt="She ___ (not / see) it.", options=[], answer="didn't see|did not see", explanation="didn't + base verb."),
        ]
        db.add(lesson)
        db.add(ReadAloudSentence(text="I think this is the third time.", level="A2", focus="th"))
        db.add(Scenario(
            slug="cafe-order", title="Ordering at a café", description="Order a drink.", level="A1",
            ai_role="a waiter", user_role="a customer", goal="Order a coffee.",
            opening_line="Hi! What can I get you?", position=1,
        ))
        db.add(PracticeText(
            slug="reading-trip", kind="reading", title="A trip", level="A2", position=1,
            body="We packed our luggage and took the train. word0 is here too.",
            questions=[
                {"question": "How did they travel?", "options": ["Bus", "Train"], "answer": 1},
                {"question": "What did they pack?", "options": ["Luggage", "Food"], "answer": 0},
            ],
        ))
        db.add(WritingPrompt(
            slug="my-day", title="My day", level="A1", position=1, min_words=10, max_words=50,
            prompt="Describe your day.",
        ))
        db.commit()


@pytest.fixture(autouse=True)
def _default_ai_provider(monkeypatch):
    """Tests use the Claude path unless they choose another. The real .env may say gemini."""
    from app.config import settings
    monkeypatch.setattr(settings, "ai_provider", "anthropic")


@pytest.fixture
def client():
    """A fresh database and test client for every test."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    _add_sample_data()
    check_limiter.reset()
    chat_limiter.reset()
    tutor_limiter.reset()
    writing_limiter.reset()
    signup_limiter.reset()
    forgot_limiter.reset()
    login_throttle.reset()
    app.dependency_overrides[get_db] = override_get_db  # Swap the real DB for the test DB
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client, email="amy@example.com"):
    """Create a user and return the headers that prove we're logged in."""
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "display_name": "Amy"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
def headers(client):
    return register(client)
