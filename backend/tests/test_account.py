"""Tests for account basics: passwords, reset links, deleting an account, login limits."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.models import PasswordResetToken, UserWord, XpEvent
from app.routers import auth
from tests.conftest import TestSession, register

LOGIN = "/api/v1/auth/login"


def login(client, password="secret123", email="amy@example.com"):
    return client.post(LOGIN, json={"email": email, "password": password})


@pytest.fixture
def outbox(monkeypatch):
    """Catch emails instead of printing them. Returns the list of sent emails."""
    sent = []
    monkeypatch.setattr(auth, "send_email", lambda to, subject, body: sent.append({"to": to, "subject": subject, "body": body}))
    return sent


def reset_token_from(email_body: str) -> str:
    return email_body.split("reset-password?token=")[1].split()[0]


# ---------- Change password ----------

def test_change_password_logs_out_other_devices(client, headers):
    other_device = {"Authorization": f"Bearer {login(client).json()['access_token']}"}

    wrong = client.post("/api/v1/auth/change-password", json={"current_password": "nope", "new_password": "newsecret1"}, headers=headers)
    assert wrong.status_code == 403

    res = client.post("/api/v1/auth/change-password", json={"current_password": "secret123", "new_password": "newsecret1"}, headers=headers)
    assert res.status_code == 200
    new_headers = {"Authorization": f"Bearer {res.json()['access_token']}"}

    assert client.get("/api/v1/auth/me", headers=new_headers).status_code == 200   # This device: still in
    assert client.get("/api/v1/auth/me", headers=other_device).status_code == 401  # Old tokens: out
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert login(client).status_code == 401
    assert login(client, "newsecret1").status_code == 200


# ---------- Forgot / reset password ----------

def test_forgot_password_same_answer_for_unknown_email(client, headers, outbox):
    known = client.post("/api/v1/auth/forgot-password", json={"email": "amy@example.com"}).json()
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"}).json()
    assert known == unknown  # Can't be used to find out who has an account
    assert [e["to"] for e in outbox] == ["amy@example.com"]  # But only real users get an email


def test_reset_password_flow(client, headers, outbox):
    client.post("/api/v1/auth/forgot-password", json={"email": "AMY@example.com"})
    token = reset_token_from(outbox[0]["body"])

    with TestSession() as db:  # Only the hash is stored, never the token itself
        stored = db.scalar(select(PasswordResetToken.token_hash))
    assert stored != token and len(stored) == 64

    res = client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "brandnew1"})
    assert res.status_code == 200
    assert login(client, "brandnew1").status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401  # Logged out everywhere

    # A link works only once.
    again = client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "another12"})
    assert again.status_code == 400


def test_expired_or_fake_reset_links_fail(client, headers, outbox):
    client.post("/api/v1/auth/forgot-password", json={"email": "amy@example.com"})
    token = reset_token_from(outbox[0]["body"])
    with TestSession() as db:
        record = db.scalar(select(PasswordResetToken))
        record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    assert client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "brandnew1"}).status_code == 400
    fake = client.post("/api/v1/auth/reset-password", json={"token": "x" * 43, "new_password": "brandnew1"})
    assert fake.status_code == 400


# ---------- Delete account ----------

def test_delete_account_removes_all_data(client, headers):
    client.post("/api/v1/vocabulary/words/1/learn", headers=headers)
    client.post("/api/v1/vocabulary/review/1", json={"quality": 4}, headers=headers)  # Creates an XP event

    wrong = client.request("DELETE", "/api/v1/auth/me", json={"password": "nope"}, headers=headers)
    assert wrong.status_code == 403

    res = client.request("DELETE", "/api/v1/auth/me", json={"password": "secret123"}, headers=headers)
    assert res.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert login(client).status_code == 401

    with TestSession() as db:  # Nothing of Amy's is left
        assert db.scalar(select(func.count(UserWord.id))) == 0
        assert db.scalar(select(func.count(XpEvent.id))) == 0

    # The email can be used again for a new account.
    register(client)


# ---------- Login limits ----------

def test_too_many_wrong_passwords_blocks_login(client, headers):
    for _ in range(5):
        assert login(client, "wrong-guess").status_code == 401
    # Now even the RIGHT password is refused for a while.
    assert login(client).status_code == 429
    # Other accounts aren't affected.
    register(client, email="bob@example.com")
    assert login(client, email="bob@example.com").status_code == 200


def test_successful_login_resets_the_count(client, headers):
    for _ in range(4):
        login(client, "wrong-guess")
    assert login(client).status_code == 200
    for _ in range(4):
        login(client, "wrong-guess")
    assert login(client).status_code == 200  # Would be blocked if the count hadn't reset
