"""
conftest.py — Shared setup for all tests. pytest loads this file automatically.

Tests use a temporary in-memory SQLite database instead of PostgreSQL,
so they are fast and never touch your real data.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import GrammarExercise, GrammarLesson, ReadAloudSentence, Scenario, Word
from app.routers.grammar import check_limiter
from app.routers.speaking import chat_limiter
from app.routers.tutor import tutor_limiter

# StaticPool keeps one shared connection so the in-memory database survives between calls.
engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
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
        db.commit()


@pytest.fixture
def client():
    """A fresh database and test client for every test."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    _add_sample_data()
    check_limiter.reset()
    chat_limiter.reset()
    tutor_limiter.reset()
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
