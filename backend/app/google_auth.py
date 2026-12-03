"""
google_auth.py — "Sign in with Google" (Gmail accounts).

HOW IT WORKS
  1. The browser shows Google's own sign-in button. The person picks their Google/Gmail account.
  2. Google gives the browser a signed "ID token": a short note saying "this is <name>, <email>".
  3. The browser sends that token to our backend (POST /auth/google).
  4. We check the signature with Google's public keys, check it was made for OUR app
     (the client ID), and check it's not expired. Only then do we trust the email.

We ask Google only for who you are (name, email). We don't request access to your Gmail messages.
"""

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.config import settings


class GoogleAuthError(Exception):
    """The token is missing, fake, expired, or made for a different app."""


def verify_google_credential(credential: str) -> dict:
    """Return {sub, email, name, email_verified} from a Google ID token, or raise GoogleAuthError."""
    if not settings.google_client_id:
        raise GoogleAuthError("Google sign-in isn't set up yet.")
    try:
        info = id_token.verify_oauth2_token(credential, google_requests.Request(), settings.google_client_id)
    except ValueError as e:  # google-auth raises ValueError for any bad or expired token
        raise GoogleAuthError("That Google sign-in didn't work. Please try again.") from e
    if info.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise GoogleAuthError("That Google sign-in didn't work. Please try again.")
    return {
        "sub": info["sub"],
        "email": info.get("email", "").lower(),
        "name": info.get("name") or info.get("email", "").split("@")[0],
        "email_verified": bool(info.get("email_verified")),
    }
