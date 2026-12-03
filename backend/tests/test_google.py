"""Tests for 'Sign in with Google'. The real Google check is replaced with a fake."""

import pytest
from sqlalchemy import select

from app.config import settings
from app.google_auth import GoogleAuthError
from app.models import User
from app.routers import auth
from tests.conftest import TestSession, register

GOOGLE = "/api/v1/auth/google"
TOKEN = "x" * 30  # Long enough to pass the length check; the fake decides what it means


@pytest.fixture
def google(monkeypatch):
    """Turn Google sign-in on, and let each test decide what Google 'says' about a token."""
    monkeypatch.setattr(settings, "google_client_id", "test-client-id.apps.googleusercontent.com")
    answer = {"value": None}

    def fake_verify(credential):
        if answer["value"] is None:
            raise GoogleAuthError("That Google sign-in didn't work. Please try again.")
        return answer["value"]

    monkeypatch.setattr(auth, "verify_google_credential", fake_verify)
    return answer


def person(sub="google-123", email="Amy@Gmail.com", verified=True, name="Amy Smith"):
    return {"sub": sub, "email": email.lower(), "name": name, "email_verified": verified}


def test_google_sign_in_creates_account_without_password(client, google):
    google["value"] = person()
    res = client.post(GOOGLE, json={"credential": TOKEN})
    assert res.status_code == 200
    body = res.json()
    assert body["user"]["email"] == "amy@gmail.com"
    assert body["user"]["display_name"] == "Amy Smith"
    with TestSession() as db:
        user = db.scalar(select(User).where(User.email == "amy@gmail.com"))
        assert user.hashed_password is None and user.google_sub == "google-123"
    # Password login doesn't work for a Google-only account
    assert client.post("/api/v1/auth/login", json={"email": "amy@gmail.com", "password": "anything1"}).status_code == 401


def test_second_sign_in_returns_same_account(client, google):
    google["value"] = person()
    first = client.post(GOOGLE, json={"credential": TOKEN}).json()["user"]["id"]
    second = client.post(GOOGLE, json={"credential": TOKEN}).json()["user"]["id"]
    assert first == second


def test_links_to_existing_password_account_with_same_verified_email(client, headers, google):
    google["value"] = person(email="amy@example.com")
    res = client.post(GOOGLE, json={"credential": TOKEN})
    assert res.status_code == 200
    # Still the same account, and the password still works too
    assert res.json()["user"]["id"] == client.get("/api/v1/auth/me", headers=headers).json()["id"]
    assert client.post("/api/v1/auth/login", json={"email": "amy@example.com", "password": "secret123"}).status_code == 200


def test_unverified_google_email_is_refused(client, google):
    google["value"] = person(verified=False)
    assert client.post(GOOGLE, json={"credential": TOKEN}).status_code == 400


def test_bad_token_is_refused(client, google):
    assert client.post(GOOGLE, json={"credential": TOKEN}).status_code == 401


def test_google_sign_in_off_without_client_id(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "")
    assert client.post(GOOGLE, json={"credential": TOKEN}).status_code == 503


def test_google_only_account_can_delete_itself_without_password(client, google):
    google["value"] = person()
    tok = client.post(GOOGLE, json={"credential": TOKEN}).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    assert client.request("DELETE", "/api/v1/auth/me", json={"password": ""}, headers=h).status_code == 200
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401


def test_google_only_account_must_use_reset_to_add_password(client, google, monkeypatch):
    google["value"] = person()
    tok = client.post(GOOGLE, json={"credential": TOKEN}).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    res = client.post("/api/v1/auth/change-password", json={"current_password": "whatever1", "new_password": "newsecret1"}, headers=h)
    assert res.status_code == 400
