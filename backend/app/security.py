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

import bcrypt
import jwt

from app.config import settings


def hash_password(plain: str) -> str:
    # gensalt() adds random "salt" so two users with the same password get different hashes.
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    # The "payload" is what's inside the token. "sub" (subject) = who it belongs to.
    payload = {"sub": str(user_id), "exp": expires}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int | None:
    """Return the user id inside the token, or None if the token is fake or expired."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
