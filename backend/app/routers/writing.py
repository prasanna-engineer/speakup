"""
routers/writing.py — Writing practice with AI feedback (Phase 6).

Endpoints (all need login, all start with /api/v1/writing):
  GET  /prompts                     writing tasks
  GET  /prompts/{slug}              one task
  POST /prompts/{slug}/submit       send your text, get AI feedback
  GET  /submissions                 your past writing (newest first)
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import ai
from app.database import get_db
from app.deps import get_current_user
from app.gamification import XP, award_xp
from app.models import User, WritingPrompt, WritingSubmission
from app.rate_limit import RateLimiter
from app.schemas import WritingFeedback, WritingIn, WritingPromptOut, WritingSubmissionOut

router = APIRouter(prefix="/writing", tags=["writing"])

writing_limiter = RateLimiter(max_calls=10, per_seconds=60 * 60)  # Longer texts cost more, so a lower limit


def _get_prompt(db: Session, slug: str) -> WritingPrompt:
    prompt = db.scalar(select(WritingPrompt).where(WritingPrompt.slug == slug))
    if prompt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Writing task not found")
    return prompt


def _to_out(sub: WritingSubmission, xp: int = 0) -> WritingSubmissionOut:
    return WritingSubmissionOut(
        id=sub.id,
        prompt_slug=sub.prompt.slug,
        prompt_title=sub.prompt.title,
        text=sub.text,
        feedback=WritingFeedback.model_validate(sub.feedback),
        created_at=sub.created_at,
        xp=xp,
    )


@router.get("/prompts", response_model=list[WritingPromptOut])
def list_prompts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(select(WritingPrompt).order_by(WritingPrompt.position)).all()


@router.get("/prompts/{slug}", response_model=WritingPromptOut)
def get_prompt(slug: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_prompt(db, slug)


@router.post("/prompts/{slug}/submit", response_model=WritingSubmissionOut)
def submit(slug: str, body: WritingIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prompt = _get_prompt(db, slug)
    if not ai.is_configured():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "AI writing feedback isn't set up yet. Add AI_PROVIDER and its key to backend/.env.",
        )
    words = len(body.text.split())
    if words < prompt.min_words // 2:  # Allow some flexibility, but not a one-liner
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Please write at least {prompt.min_words} words (you have {words}).")
    if not writing_limiter.allow(user.id):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "You've sent a lot of writing this hour. Try again later.")

    try:
        feedback = ai.writing_feedback(prompt.prompt, prompt.level, body.text.strip(), learner_level=user.level)
    except ai.AIError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e

    sub = WritingSubmission(user_id=user.id, prompt=prompt, text=body.text.strip(), feedback=feedback.model_dump())
    db.add(sub)
    xp = award_xp(db, user, "writing", XP["writing"])
    db.commit()
    db.refresh(sub)
    return _to_out(sub, xp)


@router.get("/submissions", response_model=list[WritingSubmissionOut])
def my_submissions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    subs = db.scalars(
        select(WritingSubmission)
        .options(selectinload(WritingSubmission.prompt))
        .where(WritingSubmission.user_id == user.id)
        .order_by(WritingSubmission.id.desc())
        .limit(20)
    ).all()
    return [_to_out(s) for s in subs]
