"""
security.py — Password hashing and login tokens.

PASSWORD HASHING
  We never save the real password. bcrypt turns "mypassword" into a scrambled
  string like "$2b$12$Kix...". You cannot reverse it. To log in, we hash what
  the user typed and compare.

JWT (JSON Web Token)
  After login, we give the browser a token: a signed note saying
  "this is user 7, valid until 5 pm". The browser sends it with every request.
  Because it's signed with JWT_SECRET, nobody can fake or edit it.
"""

from datetime import datetime, timedelta, timezone

import hashlib
import secrets

import bcrypt
import jwt

from app.config import settings


def hash_password(plain: str) -> str:
    # gensalt() adds random "salt" so two users with the same password get different hashes.
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str | None) -> bool:
    if not hashed:  # Google-only accounts have no password, so nothing can match
        return False
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(user_id: int, token_version: int = 0) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    # The "payload" is what's inside the token. "sub" (subject) = who it belongs to.
    # "ver" = the user's token_version when the token was made. Changing your password
    # adds 1 to token_version, so every OLD token stops working (logs out other devices).
    payload = {"sub": str(user_id), "ver": token_version, "exp": expires}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> tuple[int, int] | None:
    """Return (user id, token version) from the token, or None if it's fake or expired."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return int(payload["sub"]), int(payload.get("ver", 0))
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Password reset tokens
# ---------------------------------------------------------------------------
# A reset link contains a long random token. We store only its SHA-256 hash, so even
# someone who could read the database couldn't use the links. (Like passwords, but
# a fast hash is fine here because the token is long and random, not a human password.)

def new_reset_token() -> tuple[str, str]:
    """Returns (token to put in the email link, hash to store in the database)."""
    token = secrets.token_urlsafe(32)  # 43 random URL-safe characters
    return token, hash_reset_token(token)


def hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
