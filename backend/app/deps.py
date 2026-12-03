"""
deps.py — Shared "dependencies" for endpoints.

get_current_user reads the token from the request, checks it, and returns
the logged-in User. Any endpoint that needs login just adds:

    user: User = Depends(get_current_user)

If the token is missing or wrong, FastAPI stops and returns 401 Unauthorized.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import decode_access_token

# Reads the "Authorization: Bearer <token>" header. auto_error=False lets us write our own error.
bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Please log in again",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized

    decoded = decode_access_token(creds.credentials)
    if decoded is None:
        raise unauthorized
    user_id, token_version = decoded

    user = db.get(User, user_id)  # Find the user by primary key
    # If the password was changed after this token was made, the versions differ: reject it.
    if user is None or user.token_version != token_version:
        raise unauthorized
    return user
