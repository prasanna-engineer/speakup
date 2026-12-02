"""
routers/auth.py — Sign up, log in, and "who am I?".

Endpoints (all start with /api/v1/auth):
  POST /register  → create an account, return a token
  POST /login     → check email + password, return a token
  GET  /me        → return the logged-in user
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import LoginIn, RegisterIn, TokenOut, UserOut
from app.security import create_access_token, hash_password, verify_password

# prefix is added in front of every path below. tags group them on the /docs page.
router = APIRouter(prefix="/auth", tags=["auth"])


# status_code=201 means "Created". response_model controls what JSON goes back.
@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    # `body` is already validated by Pydantic (see RegisterIn in schemas.py).
    email = body.email.lower()

    # SELECT * FROM users WHERE email = ...   (scalar = give me one object or None)
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    user = User(
        email=email,
        hashed_password=hash_password(body.password),
        display_name=body.display_name.strip(),
    )
    db.add(user)      # Stage the new row
    db.commit()       # Save it to the database for real
    db.refresh(user)  # Reload it so user.id is filled in

    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))

    # Same message for "no such email" and "wrong password", so attackers can't
    # find out which emails have accounts.
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")

    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    # get_current_user already did all the work. FastAPI turns `user` into UserOut JSON.
    return user
