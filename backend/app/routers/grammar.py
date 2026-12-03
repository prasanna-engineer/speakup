"""
routers/grammar.py — Grammar lessons, exercises and the AI sentence checker.

Endpoints (all need login, all start with /api/v1/grammar):
  GET  /lessons                    list lessons + your progress in each
  GET  /lessons/{slug}             one lesson with its exercises (answers hidden)
  POST /exercises/{id}/answer      check your answer, get the explanation
  POST /check                      AI checks a sentence you wrote
"""

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import ai
from app.database import get_db
from app.deps import get_current_user
from app.gamification import XP, award_xp
from app.models import ExerciseAttempt, GrammarExercise, GrammarLesson, User
from app.rate_limit import RateLimiter
from app.schemas import AnswerIn, AnswerResult, LessonDetail, LessonSummary, SentenceCheck, SentenceIn

router = APIRouter(prefix="/grammar", tags=["grammar"])

# Each AI call costs money, so each user may check at most 20 sentences per hour.
check_limiter = RateLimiter(max_calls=20, per_seconds=60 * 60)


def normalize(text: str) -> str:
    """
    Make answers comparable: "  Doesn’t  Drink. " → "doesn't drink"
    - lower case
    - curly apostrophe ’ → straight '
    - many spaces → one space
    - remove spaces and . ! ? at the start/end
    """
    text = text.lower().replace("’", "'")
    text = re.sub(r"\s+", " ", text)  # \s+ means "one or more spaces/tabs/newlines"
    return text.strip(" .!?")


def is_correct(exercise: GrammarExercise, given: str) -> bool:
    # One exercise can accept several answers, written as "doesn't drink|does not drink".
    accepted = {normalize(a) for a in exercise.answer.split("|")}
    return normalize(given) in accepted


@router.get("/lessons", response_model=list[LessonSummary])
def list_lessons(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lessons = db.scalars(
        select(GrammarLesson).options(selectinload(GrammarLesson.exercises)).order_by(GrammarLesson.position)
    ).all()

    # The ids of exercises this user has answered correctly at least once.
    solved = set(
        db.scalars(
            select(ExerciseAttempt.exercise_id).where(
                ExerciseAttempt.user_id == user.id, ExerciseAttempt.is_correct.is_(True)
            )
        )
    )

    return [
        LessonSummary(
            slug=lesson.slug,
            title=lesson.title,
            level=lesson.level,
            summary=lesson.summary,
            total_exercises=len(lesson.exercises),
            # sum(1 for ...) counts how many items match the condition
            solved_exercises=sum(1 for ex in lesson.exercises if ex.id in solved),
        )
        for lesson in lessons
    ]


@router.get("/lessons/{slug}", response_model=LessonDetail)
def get_lesson(slug: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lesson = db.scalar(
        select(GrammarLesson).options(selectinload(GrammarLesson.exercises)).where(GrammarLesson.slug == slug)
    )
    if lesson is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lesson not found")
    # response_model=LessonDetail uses ExerciseOut, which has no `answer` field,
    # so FastAPI automatically leaves the answers out of the JSON.
    return lesson


@router.post("/exercises/{exercise_id}/answer", response_model=AnswerResult)
def answer_exercise(
    exercise_id: int,
    body: AnswerIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exercise = db.get(GrammarExercise, exercise_id)
    if exercise is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exercise not found")

    correct = is_correct(exercise, body.answer)
    if correct:
        # XP only the FIRST time you solve an exercise, so repeating it can't farm points.
        solved_before = db.scalar(select(ExerciseAttempt.id).where(
            ExerciseAttempt.user_id == user.id,
            ExerciseAttempt.exercise_id == exercise.id,
            ExerciseAttempt.is_correct.is_(True),
        ).limit(1))
        if solved_before is None:
            award_xp(db, user, "grammar", XP["grammar_first_solve"])
    db.add(ExerciseAttempt(user_id=user.id, exercise_id=exercise.id, given_answer=body.answer, is_correct=correct))
    db.commit()

    return AnswerResult(
        correct=correct,
        correct_answer=exercise.answer.split("|")[0],  # Show the first accepted answer
        explanation=exercise.explanation,
    )


@router.post("/check", response_model=SentenceCheck)
def check_sentence(body: SentenceIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not ai.is_configured():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "The AI checker isn't set up yet. Add AI_PROVIDER and its key to backend/.env.",
        )
    if not check_limiter.allow(user.id):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "You've checked a lot of sentences. Try again in an hour.")

    try:
        result = ai.check_sentence(body.sentence, level=user.level)
    except ai.AIError as e:
        # 502 = "the service we depend on failed". The message is safe to show to the learner.
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    award_xp(db, user, "sentence_check", XP["sentence_check"])
    db.commit()
    return result
