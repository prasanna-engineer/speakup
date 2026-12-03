"""
routers/placement.py — A short test that sets your starting level.

Endpoints (all need login, all start with /api/v1/placement):
  GET  /questions   12 questions from A1 to B2 (answers hidden)
  POST /submit      check answers, set your level
  POST /skip        skip the test (keep level A1; you can change it on your profile)

HOW THE LEVEL IS CHOSEN
  Questions are grouped by level (A1, A2, B1, B2). Going up from A1, you
  "pass" a level if you get at least 2 of its 3 questions right. Your level is
  the level ABOVE the highest one you passed in a row (capped at B2), because
  that's the level that will challenge you a bit. Fail A1 → you start at A1.
"""

import json
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.gamification import XP, award_xp
from app.models import User
from app.schemas import PlacementIn, PlacementQuestionOut, PlacementResult, UserOut

router = APIRouter(prefix="/placement", tags=["placement"])

LEVEL_ORDER = ["A1", "A2", "B1", "B2"]
PASS_MARK = 2  # Correct answers needed (out of 3) to pass a level


@lru_cache  # Read the file once, then remember it
def load_questions() -> list[dict]:
    path = Path(__file__).parent.parent / "seed_data" / "placement.json"
    return json.loads(path.read_text(encoding="utf-8"))


def level_from_answers(questions: list[dict], answers: list[int]) -> tuple[str, int]:
    """Returns (level, number correct). Pure logic: easy to test."""
    correct_by_level = {lvl: 0 for lvl in LEVEL_ORDER}
    for q, given in zip(questions, answers):
        if given == q["answer"]:
            correct_by_level[q["level"]] += 1

    passed = 0  # How many levels in a row (from A1 up) were passed
    for lvl in LEVEL_ORDER:
        if correct_by_level[lvl] >= PASS_MARK:
            passed += 1
        else:
            break
    level = LEVEL_ORDER[min(passed, len(LEVEL_ORDER) - 1)]
    return level, sum(correct_by_level.values())


@router.get("/questions", response_model=list[PlacementQuestionOut])
def questions(user: User = Depends(get_current_user)):
    return [PlacementQuestionOut(question=q["question"], options=q["options"]) for q in load_questions()]


@router.post("/submit", response_model=PlacementResult)
def submit(body: PlacementIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    qs = load_questions()
    if len(body.answers) != len(qs):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Please answer all {len(qs)} questions.")
    level, correct = level_from_answers(qs, body.answers)

    first_time = not user.placement_done
    user.level = level
    user.placement_done = True
    if first_time:
        award_xp(db, user, "placement", XP["placement"])
    db.commit()
    return PlacementResult(level=level, correct=correct, total=len(qs))


@router.post("/skip", response_model=UserOut)
def skip(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    user.placement_done = True
    db.commit()
    return user
