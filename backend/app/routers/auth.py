"""
routers/auth.py — Accounts: sign up, log in, profile, passwords, deleting an account.

Endpoints (all start with /api/v1/auth):
  POST   /register         → create an account, return a token
  POST   /login            → check email + password, return a token
  GET    /me               → return the logged-in user
  PATCH  /me               → change your name, level, daily goal or leaderboard setting
  DELETE /me               → delete your account and all your data (asks for your password)
  POST   /change-password  → change your password (logs out your other devices)
  POST   /forgot-password  → email a reset link (always answers the same, see below)
  POST   /reset-password   → set a new password using the link's token
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.email import send_email
from app.google_auth import GoogleAuthError, verify_google_credential
from app.models import PasswordResetToken, User
from app.rate_limit import LoginThrottle, RateLimiter
from app.schemas import (
    ChangePasswordIn,
    GoogleLoginIn,
    DeleteAccountIn,
    ForgotPasswordIn,
    LoginIn,
    MessageOut,
    ProfileUpdate,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
    UserOut,
)
from app.security import create_access_token, hash_password, hash_reset_token, new_reset_token, verify_password

# prefix is added in front of every path below. tags group them on the /docs page.
router = APIRouter(prefix="/auth", tags=["auth"])

RESET_LINK_MINUTES = 60
login_throttle = LoginThrottle(max_failures=5, window_seconds=15 * 60)  # 5 wrong passwords → wait 15 min
signup_limiter = RateLimiter(max_calls=10, per_seconds=60 * 60)       # Per IP address: slows down spam accounts
forgot_limiter = RateLimiter(max_calls=5, per_seconds=60 * 60)        # Per IP address: stops email flooding


def _client_ip(request: Request) -> str:
    # request.client is None in some test setups, so fall back to a fixed value.
    return request.client.host if request.client else "unknown"


def _token_for(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user.id, user.token_version), user=UserOut.model_validate(user))


# status_code=201 means "Created". response_model controls what JSON goes back.
@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    if not signup_limiter.allow(_client_ip(request)):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many sign-ups from this network. Try again later.")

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
    return _token_for(user)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    email = body.email.lower()
    key = f"{email}|{_client_ip(request)}"  # Block guessing on THIS account from THIS network
    if login_throttle.is_blocked(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many wrong passwords. Please wait 15 minutes, or reset your password.")

    user = db.scalar(select(User).where(User.email == email))
    # Same message for "no such email" and "wrong password", so attackers can't
    # find out which emails have accounts.
    if user is None or not verify_password(body.password, user.hashed_password):
        login_throttle.record_failure(key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")

    login_throttle.reset(key)
    return _token_for(user)


@router.post("/google", response_model=TokenOut)
def google_sign_in(body: GoogleLoginIn, request: Request, db: Session = Depends(get_db)):
    """
    Sign in (or sign up) with a Google account.
    1. Check Google's token is genuine (google_auth.py).
    2. Find the account by Google's id, or else by email, or else create a new one.
    """
    if not settings.google_client_id:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google sign-in isn't set up yet.")
    if not signup_limiter.allow(_client_ip(request)):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts from this network. Try again later.")
    try:
        info = verify_google_credential(body.credential)
    except GoogleAuthError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(e)) from e

    user = db.scalar(select(User).where(User.google_sub == info["sub"]))
    if user is None and info["email_verified"]:
        # Same email as an existing password account: link them. Google has checked the
        # email belongs to this person, so this is safe.
        user = db.scalar(select(User).where(User.email == info["email"]))
        if user is not None:
            user.google_sub = info["sub"]
    if user is None:
        if not info["email_verified"]:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please verify your Google email first.")
        user = User(email=info["email"], hashed_password=None, google_sub=info["sub"], display_name=info["name"][:100].strip() or "Learner")
        db.add(user)
    db.commit()
    db.refresh(user)
    return _token_for(user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    # get_current_user already did all the work. FastAPI turns `user` into UserOut JSON.
    return user


@router.patch("/me", response_model=UserOut)
def update_me(body: ProfileUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # exclude_unset=True gives only the fields the browser actually sent.
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if "display_name" in changes:
        changes["display_name"] = changes["display_name"].strip()
    for field, value in changes.items():
        setattr(user, field, value)  # setattr(user, "level", "B1") is the same as user.level = "B1"
    db.commit()
    return user


@router.delete("/me", response_model=MessageOut)
def delete_me(body: DeleteAccountIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.hashed_password is not None and not verify_password(body.password, user.hashed_password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "That password isn't right.")
    # Every other table points at users with ondelete="CASCADE", so the database
    # removes all of this user's rows (words, attempts, chats, XP...) too.
    db.delete(user)
    db.commit()
    return MessageOut(message="Your account and all your data have been deleted.")


@router.post("/change-password", response_model=TokenOut)
def change_password(body: ChangePasswordIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.hashed_password is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This account signs in with Google. Use 'Forgot password' to add a password.")
    if not verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your current password isn't right.")
    user.hashed_password = hash_password(body.new_password)
    user.token_version += 1  # Old tokens (other devices) stop working
    db.commit()
    return _token_for(user)  # A fresh token, so THIS device stays logged in


@router.post("/forgot-password", response_model=MessageOut)
def forgot_password(body: ForgotPasswordIn, request: Request, db: Session = Depends(get_db)):
    # Always the same answer, whether or not the email has an account (no account guessing).
    answer = MessageOut(message="If that email has an account, we've sent a link to reset the password.")
    if not forgot_limiter.allow(_client_ip(request)):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please try again later.")

    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None:
        return answer

    token, token_hash = new_reset_token()
    db.add(PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=RESET_LINK_MINUTES),
    ))
    db.commit()

    link = f"{settings.frontend_url}/reset-password?token={token}"
    send_email(
        to=user.email,
        subject="Reset your SpeakUp password",
        body=(
            f"Hi {user.display_name},\n\nSomeone (hopefully you) asked to reset your SpeakUp password.\n"
            f"Open this link within {RESET_LINK_MINUTES} minutes to choose a new one:\n\n{link}\n\n"
            "If you didn't ask for this, you can ignore this email. Your password won't change."
        ),
    )
    return answer


@router.post("/reset-password", response_model=MessageOut)
def reset_password(body: ResetPasswordIn, db: Session = Depends(get_db)):
    record = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_reset_token(body.token)))
    now = datetime.now(timezone.utc)

    # SQLite (used in tests) returns times without a timezone; treat them as UTC.
    expires = record.expires_at if record else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    if record is None or record.used_at is not None or expires < now:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This link is invalid or has expired. Please ask for a new one.")

    user = db.get(User, record.user_id)
    user.hashed_password = hash_password(body.new_password)
    user.token_version += 1  # Log out everywhere, in case someone else knew the old password
    record.used_at = now
    # Any other unused links for this user stop working too.
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)
    )
    db.commit()
    return MessageOut(message="Your password has been changed. You can log in now.")
