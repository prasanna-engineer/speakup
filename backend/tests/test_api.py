"""
API tests. They use a temporary in-memory SQLite database instead of
PostgreSQL, so tests are fast and never touch your real data.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Word

# StaticPool keeps one shared connection so the in-memory database survives between calls.
engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestSession = sessionmaker(bind=engine, expire_on_commit=False)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    """A fresh database and test client for every test."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestSession() as db:
        db.add_all(
            Word(word=f"word{i}", meaning=f"meaning {i}", part_of_speech="noun", topic="travel")
            for i in range(5)
        )
        db.commit()
    app.dependency_overrides[get_db] = override_get_db  # Swap the real DB for the test DB
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client, email="amy@example.com"):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "display_name": "Amy"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_register_login_and_me(client):
    register(client)
    res = client.post("/api/v1/auth/login", json={"email": "amy@example.com", "password": "secret123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["display_name"] == "Amy"


def test_wrong_password_is_rejected(client):
    register(client)
    res = client.post("/api/v1/auth/login", json={"email": "amy@example.com", "password": "nope12345"})
    assert res.status_code == 401


def test_duplicate_email_is_rejected(client):
    register(client)
    res = client.post(
        "/api/v1/auth/register",
        json={"email": "AMY@example.com", "password": "secret123", "display_name": "Amy 2"},
    )
    assert res.status_code == 409


def test_vocabulary_needs_login(client):
    assert client.get("/api/v1/vocabulary/topics").status_code == 401


def test_learn_review_flow(client):
    headers = register(client)
    word_id = client.get("/api/v1/vocabulary/words", headers=headers).json()[0]["id"]

    assert client.post(f"/api/v1/vocabulary/words/{word_id}/learn", headers=headers).status_code == 201
    due = client.get("/api/v1/vocabulary/review", headers=headers).json()
    assert [c["word"]["id"] for c in due] == [word_id]

    res = client.post(f"/api/v1/vocabulary/review/{word_id}", json={"quality": 4}, headers=headers)
    assert res.json()["interval_days"] == 1
    # Reviewed → not due again until tomorrow
    assert client.get("/api/v1/vocabulary/review", headers=headers).json() == []

    stats = client.get("/api/v1/vocabulary/stats", headers=headers).json()
    assert stats == {"learning": 1, "due_today": 0, "mastered": 0, "total_words": 5}


def test_quiz_has_four_options_with_correct_answer(client):
    headers = register(client)
    questions = client.get("/api/v1/vocabulary/quiz?count=3", headers=headers).json()
    assert len(questions) == 3
    for q in questions:
        assert len(q["options"]) == 4
        assert q["options"][q["answer_index"]] == q["word"].replace("word", "meaning ")
