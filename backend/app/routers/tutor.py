"""
routers/tutor.py — Chat with the AI tutor agent.

Endpoints (all need login, all start with /api/v1/tutor):
  GET  /conversation   your current tutor chat (empty if you haven't started one)
  POST /messages       send a message; the tutor may use tools, then replies
  POST /new            start a fresh chat
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ai
from app.database import get_db
from app.deps import get_current_user
from app.models import TutorConversation, TutorMessage, User
from app.rate_limit import RateLimiter
from app.schemas import MessageIn, TutorConversationOut, TutorMessageOut
from app.tutor_tools import run_tool

router = APIRouter(prefix="/tutor", tags=["tutor"])

MAX_MESSAGES_PER_CHAT = 20  # Long chats get slow and costly; start a new one after this
# One tutor message can mean several AI calls (one per tool step), so the limit is lower.
tutor_limiter = RateLimiter(max_calls=30, per_seconds=60 * 60)


def _latest(db: Session, user: User) -> TutorConversation | None:
    return db.scalar(
        select(TutorConversation)
        .where(TutorConversation.user_id == user.id)
        .order_by(TutorConversation.id.desc())
        .limit(1)
    )


def _to_out(conv: TutorConversation | None) -> TutorConversationOut:
    if conv is None:
        return TutorConversationOut(id=None, messages=[], messages_left=MAX_MESSAGES_PER_CHAT)
    sent = sum(1 for m in conv.messages if m.role == "user")
    return TutorConversationOut(
        id=conv.id,
        messages=[TutorMessageOut.model_validate(m) for m in conv.messages],
        messages_left=max(0, MAX_MESSAGES_PER_CHAT - sent),
    )


@router.get("/conversation", response_model=TutorConversationOut)
def get_conversation(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _to_out(_latest(db, user))


@router.post("/new", response_model=TutorConversationOut)
def new_conversation(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Create an empty chat. Because we always show the NEWEST chat, this becomes the current one.
    # Old chats stay in the database; we just stop showing them.
    conv = TutorConversation(user_id=user.id, api_messages=[])
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _to_out(conv)


@router.post("/messages", response_model=TutorConversationOut)
def send_message(body: MessageIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not ai.is_configured():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "The AI tutor isn't set up yet. Add AI_PROVIDER and its key to backend/.env.",
        )

    conv = _latest(db, user)
    if conv is None:
        conv = TutorConversation(user_id=user.id, api_messages=[])
        db.add(conv)
        db.flush()  # Gives conv an id without committing yet

    if sum(1 for m in conv.messages if m.role == "user") >= MAX_MESSAGES_PER_CHAT:
        raise HTTPException(status.HTTP_409_CONFLICT, "This chat is full. Click 'New chat' to start again.")
    if not tutor_limiter.allow(user.id):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "You've asked the tutor a lot this hour. Try again later.")

    text = body.content.strip()
    # The very first message of a chat also tells the tutor who it's talking to.
    # (We put this in a message, not the system prompt, because the system prompt must never change.)
    api_text = text
    if not conv.api_messages:
        api_text = f"<learner>Name: {user.display_name}. Level (CEFR): {user.level}.</learner>\n\n{text}"

    # The tools run for THIS user only. Claude never chooses whose data it sees.
    def tool_runner(name: str, tool_input: dict) -> tuple[str, bool]:
        return run_tool(db, user, name, tool_input)

    try:
        new_api_messages, reply, tools_used = ai.run_tutor(conv.api_messages, api_text, tool_runner)
    except ai.AIError as e:
        # Nothing is added to the chat history, so the learner can simply send again.
        # (If a tool already added words to the deck, those stay: that's fine, they asked for it.)
        db.rollback()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e

    # Append-only: a NEW list = old messages + new ones. (Assigning a new list also
    # tells SQLAlchemy the JSON column changed, so it gets saved.)
    conv.api_messages = conv.api_messages + new_api_messages
    conv.messages.append(TutorMessage(role="user", content=text, tools_used=[]))
    conv.messages.append(TutorMessage(role="assistant", content=reply, tools_used=list(dict.fromkeys(tools_used))))
    db.commit()
    return _to_out(conv)
