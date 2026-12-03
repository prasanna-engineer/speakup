"""
routers/speaking.py — Read-aloud practice and the AI conversation partner.

Endpoints (all need login, all start with /api/v1/speaking):
  Read aloud
    GET  /sentences                        sentences to practise + your best score
    POST /sentences/{id}/attempt           score what the browser heard you say
  Conversation partner
    GET  /scenarios                        role-play situations
    POST /conversations                    start a new conversation
    GET  /conversations/{id}               the conversation so far
    POST /conversations/{id}/messages      send your message, get the AI's reply
    POST /conversations/{id}/finish        end it and get feedback
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ai
from app.database import get_db
from app.deps import get_current_user
from app.gamification import XP, award_xp
from app.models import Conversation, ConversationMessage, ReadAloudAttempt, ReadAloudSentence, Scenario, User
from app.pronunciation import score_attempt
from app.rate_limit import RateLimiter
from app.schemas import (
    ConversationFeedback,
    ConversationOut,
    MessageIn,
    ReadAloudIn,
    ReadAloudResult,
    ReadAloudSentenceOut,
    ScenarioOut,
    StartConversationIn,
    WordResult,
)

router = APIRouter(prefix="/speaking", tags=["speaking"])

MAX_USER_TURNS = 15  # Keeps each conversation (and its cost) a sensible size
# Every AI reply costs money, so each user gets at most 60 AI calls per hour here.
chat_limiter = RateLimiter(max_calls=60, per_seconds=60 * 60)


# ---------------------------------------------------------------------------
# Read aloud
# ---------------------------------------------------------------------------

@router.get("/sentences", response_model=list[ReadAloudSentenceOut])
def list_sentences(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sentences = db.scalars(select(ReadAloudSentence).order_by(ReadAloudSentence.level, ReadAloudSentence.id)).all()

    # SQL: SELECT sentence_id, MAX(score) FROM read_aloud_attempts WHERE user_id = ... GROUP BY sentence_id
    best = dict(
        db.execute(
            select(ReadAloudAttempt.sentence_id, func.max(ReadAloudAttempt.score))
            .where(ReadAloudAttempt.user_id == user.id)
            .group_by(ReadAloudAttempt.sentence_id)
        ).all()
    )
    # model_copy(update=...) = "make a copy of this object, but with best_score filled in"
    return [ReadAloudSentenceOut.model_validate(s).model_copy(update={"best_score": best.get(s.id)}) for s in sentences]


@router.post("/sentences/{sentence_id}/attempt", response_model=ReadAloudResult)
def read_aloud_attempt(
    sentence_id: int,
    body: ReadAloudIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    sentence = db.get(ReadAloudSentence, sentence_id)
    if sentence is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sentence not found")

    score, words = score_attempt(sentence.text, body.transcript)
    db.add(ReadAloudAttempt(user_id=user.id, sentence_id=sentence.id, transcript=body.transcript, score=score))
    award_xp(db, user, "read_aloud", score // 20)  # 0–5 XP: a better reading earns more
    db.commit()

    best = db.scalar(
        select(func.max(ReadAloudAttempt.score)).where(
            ReadAloudAttempt.user_id == user.id, ReadAloudAttempt.sentence_id == sentence.id
        )
    )
    return ReadAloudResult(
        score=score,
        words=[WordResult(word=w.word, status=w.status, heard=w.heard) for w in words],
        best_score=best or score,
    )


# ---------------------------------------------------------------------------
# Conversation partner
# ---------------------------------------------------------------------------

def _require_ai():
    if not ai.is_configured():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "The AI conversation partner isn't set up yet. Add AI_PROVIDER and its key to backend/.env.",
        )


def _check_rate_limit(user: User):
    if not chat_limiter.allow(user.id):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "You've talked a lot this hour! Take a break and try again later.")


def _get_own_conversation(db: Session, conversation_id: int, user: User) -> Conversation:
    """Load a conversation, but ONLY if it belongs to the logged-in user."""
    conv = db.get(Conversation, conversation_id)
    # Same 404 for "doesn't exist" and "belongs to someone else", so nobody can
    # find out which conversation ids exist.
    if conv is None or conv.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    return conv


def _user_turns(conv: Conversation) -> int:
    return sum(1 for m in conv.messages if m.role == "user")


def _history(conv: Conversation) -> list[tuple[str, str]]:
    return [(m.role, m.content) for m in conv.messages]


def _to_out(conv: Conversation) -> ConversationOut:
    return ConversationOut(
        id=conv.id,
        scenario=ScenarioOut.model_validate(conv.scenario),
        messages=conv.messages,
        finished=conv.finished_at is not None,
        turns_left=max(0, MAX_USER_TURNS - _user_turns(conv)),
        # The feedback is stored as JSON; turn it back into a ConversationFeedback object.
        feedback=ConversationFeedback.model_validate(conv.feedback) if conv.feedback else None,
    )


@router.get("/scenarios", response_model=list[ScenarioOut])
def list_scenarios(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(select(Scenario).order_by(Scenario.position)).all()


@router.post("/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def start_conversation(body: StartConversationIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require_ai()  # No point starting a chat the AI can't answer
    scenario = db.scalar(select(Scenario).where(Scenario.slug == body.scenario_slug))
    if scenario is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scenario not found")

    conv = Conversation(user_id=user.id, scenario=scenario)
    # The AI's first line comes from the scenario, so starting a chat costs nothing.
    conv.messages = [ConversationMessage(role="assistant", content=scenario.opening_line)]
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _to_out(conv)


@router.get("/conversations/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _to_out(_get_own_conversation(db, conversation_id, user))


@router.post("/conversations/{conversation_id}/messages", response_model=ConversationOut)
def send_message(
    conversation_id: int,
    body: MessageIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = _get_own_conversation(db, conversation_id, user)
    if conv.finished_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This conversation has finished. Start a new one!")
    if _user_turns(conv) >= MAX_USER_TURNS:
        raise HTTPException(status.HTTP_409_CONFLICT, "That's the end of this conversation. Click Finish to get your feedback.")
    _require_ai()
    _check_rate_limit(user)

    user_text = body.content.strip()
    history = _history(conv) + [("user", user_text)]
    try:
        reply = ai.reply_in_role(conv.scenario, history, level=user.level)
    except ai.AIError as e:
        # Nothing was saved, so the learner can simply try sending again.
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e

    # Save both messages together, only after the AI answered.
    conv.messages.append(ConversationMessage(role="user", content=user_text))
    conv.messages.append(ConversationMessage(role="assistant", content=reply))
    db.commit()
    return _to_out(conv)


@router.post("/conversations/{conversation_id}/finish", response_model=ConversationOut)
def finish_conversation(conversation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conv = _get_own_conversation(db, conversation_id, user)
    if conv.feedback is not None:
        return _to_out(conv)  # Already finished: just show the saved feedback again
    if _user_turns(conv) == 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Say something first, then you'll get feedback!")
    _require_ai()
    _check_rate_limit(user)

    try:
        feedback = ai.conversation_feedback(conv.scenario, _history(conv), level=user.level)
    except ai.AIError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e

    conv.feedback = feedback.model_dump()  # Store as JSON in the database
    conv.finished_at = datetime.now(timezone.utc)
    award_xp(db, user, "conversation", XP["conversation"])
    db.commit()
    return _to_out(conv)
