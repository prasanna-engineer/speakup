"""
routers/path.py — The guided learning path, bite-size lessons, and mistakes practice.

Endpoints (all need login, all start with /api/v1/path):
  GET  /                          the whole path: units, lessons, which are done/unlocked
  GET  /lessons/{slug}            one lesson's exercises (answers hidden)
  POST /exercises/{id}/check      check one answer
  POST /lessons/{slug}/complete   finish a lesson: XP, and the next lesson unlocks
  GET  /mistakes                  everything you got wrong last time (path + grammar)
  POST /mistakes/complete         finish a mistakes session: XP

UNLOCKING
  Lessons unlock one after another. But you don't have to start at the very beginning:
  every unit BELOW your level (from the placement test or your profile) is open, and
  the first lesson at your level is where the path suggests you start.

MISTAKES
  An exercise is a "mistake" when your MOST RECENT answer to it was wrong. Answer it
  correctly anywhere (in a lesson or in mistakes practice) and it disappears.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app import lessons
from app.database import get_db
from app.deps import get_current_user
from app.gamification import XP, award_xp
from app.models import ExerciseAttempt, GrammarExercise, LessonCompletion, PathAttempt, PathExercise, PathLesson, PathUnit, User
from app.schemas import (
    CheckOut,
    ExerciseView,
    LessonCompleteIn,
    LessonCompleteOut,
    LessonOut,
    MistakesDoneIn,
    PathAnswerIn,
    PathLessonOut,
    PathOut,
    PathUnitOut,
    WordResult,
    XpAwarded,
)

router = APIRouter(prefix="/path", tags=["path"])

LEVEL_ORDER = ["A1", "A2", "B1", "B2", "C1"]
MAX_MISTAKES_PER_SESSION = 12


# ---------------------------------------------------------------------------
# Unlocking
# ---------------------------------------------------------------------------

def _ordered_lessons(db: Session) -> list[PathLesson]:
    units = db.scalars(select(PathUnit).options(selectinload(PathUnit.lessons)).order_by(PathUnit.position)).all()
    return [lesson for unit in units for lesson in unit.lessons]  # Flatten: every lesson, in path order


def _rank(level: str) -> int:
    return LEVEL_ORDER.index(level) if level in LEVEL_ORDER else 0


def lesson_statuses(lessons_in_order: list[PathLesson], done_ids: set[int], user_level: str) -> dict[int, str]:
    """
    Work out "done" / "current" / "open" / "locked" for every lesson. Pure logic (easy to test).

    - Lessons in units BELOW your level are open (you can review them any time).
    - The first lesson at your level is open: that's your starting point.
      (If the path has no lessons as high as your level, start at its highest level.)
    - After that, each lesson opens when the one before it is done.
    - "current" = the first open lesson from your starting point on: what to do next.
    """
    highest = max((_rank(l.unit.level) for l in lessons_in_order), default=0)
    start_rank = min(_rank(user_level), highest)

    statuses: dict[int, str] = {}
    start_given = False
    previous_done = True  # The very first lesson has nothing before it
    for lesson in lessons_in_order:
        unit_rank = _rank(lesson.unit.level)
        is_start = not start_given and unit_rank >= start_rank
        start_given = start_given or is_start

        if lesson.id in done_ids:
            statuses[lesson.id] = "done"
        elif previous_done or unit_rank < start_rank or is_start:
            statuses[lesson.id] = "open"
        else:
            statuses[lesson.id] = "locked"
        previous_done = lesson.id in done_ids

    # Prefer the first open lesson at/after the start; otherwise any open lesson (reviewing lower units).
    candidates = [l for l in lessons_in_order if statuses[l.id] == "open"]
    preferred = [l for l in candidates if _rank(l.unit.level) >= start_rank]
    if preferred or candidates:
        statuses[(preferred or candidates)[0].id] = "current"
    return statuses


def _done_ids(db: Session, user: User) -> dict[int, int]:
    """{lesson_id: best_accuracy} for the lessons this user has finished."""
    return dict(db.execute(
        select(LessonCompletion.lesson_id, LessonCompletion.best_accuracy).where(LessonCompletion.user_id == user.id)
    ).all())


# ---------------------------------------------------------------------------
# Mistakes
# ---------------------------------------------------------------------------

def _latest_wrong_ids(db: Session, model, user: User) -> list[int]:
    """
    Exercise ids whose MOST RECENT attempt by this user was wrong (newest first).
    SQL: find each exercise's latest attempt id, then keep the ones that were wrong.
    """
    latest = (
        select(model.exercise_id, func.max(model.id).label("last_id"))
        .where(model.user_id == user.id)
        .group_by(model.exercise_id)
        .subquery()
    )
    rows = db.execute(
        select(model.exercise_id)
        .join(latest, model.id == latest.c.last_id)
        .where(model.is_correct.is_(False))
        .order_by(model.id.desc())
    ).all()
    return [r[0] for r in rows]


def _mistake_count(db: Session, user: User) -> int:
    return len(_latest_wrong_ids(db, PathAttempt, user)) + len(_latest_wrong_ids(db, ExerciseAttempt, user))


def _path_view(ex: PathExercise) -> ExerciseView:
    return ExerciseView(source="path", id=ex.id, kind=ex.kind, **lessons.public_view(ex.kind, ex.data))


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("", response_model=PathOut)
def get_path(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ordered = _ordered_lessons(db)
    done = _done_ids(db, user)
    statuses = lesson_statuses(ordered, set(done), user.level)

    units: dict[int, PathUnitOut] = {}
    for lesson in ordered:
        unit = lesson.unit
        if unit.id not in units:
            units[unit.id] = PathUnitOut(slug=unit.slug, title=unit.title, description=unit.description, level=unit.level, lessons=[])
        units[unit.id].lessons.append(
            PathLessonOut(slug=lesson.slug, title=lesson.title, status=statuses[lesson.id], best_accuracy=done.get(lesson.id))
        )

    current = next((l.slug for l in ordered if statuses[l.id] == "current"), None)
    return PathOut(
        units=list(units.values()),
        next_lesson=current,
        lessons_done=len(done),
        lessons_total=len(ordered),
        mistakes_count=_mistake_count(db, user),
    )


@router.get("/lessons/{slug}", response_model=LessonOut)
def get_lesson(slug: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ordered = _ordered_lessons(db)
    lesson = next((l for l in ordered if l.slug == slug), None)
    if lesson is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lesson not found")
    if lesson_statuses(ordered, set(_done_ids(db, user)), user.level)[lesson.id] == "locked":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Finish the lessons before this one to unlock it.")

    return LessonOut(
        slug=lesson.slug,
        title=lesson.title,
        unit_title=lesson.unit.title,
        level=lesson.unit.level,
        exercises=[_path_view(ex) for ex in lesson.exercises],
    )


@router.post("/exercises/{exercise_id}/check", response_model=CheckOut)
def check_exercise(exercise_id: int, body: PathAnswerIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ex = db.get(PathExercise, exercise_id)
    if ex is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exercise not found")

    result = lessons.check(ex.kind, ex.data, body.answer)
    db.add(PathAttempt(user_id=user.id, exercise_id=ex.id, is_correct=result.correct))
    db.commit()
    return CheckOut(
        correct=result.correct,
        correct_answer=result.correct_answer,
        explanation=result.explanation,
        score=result.score,
        words=[WordResult(**w) for w in result.words],
    )


@router.post("/lessons/{slug}/complete", response_model=LessonCompleteOut)
def complete_lesson(slug: str, body: LessonCompleteIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lesson = db.scalar(select(PathLesson).options(selectinload(PathLesson.exercises)).where(PathLesson.slug == slug))
    if lesson is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lesson not found")

    # The browser reports how many it got right first time; keep the numbers sensible.
    total = min(body.total, len(lesson.exercises)) or 1
    correct = min(body.correct, total)
    accuracy = round(100 * correct / total)

    record = db.scalar(select(LessonCompletion).where(
        LessonCompletion.user_id == user.id, LessonCompletion.lesson_id == lesson.id))
    first_time = record is None
    if first_time:
        db.add(LessonCompletion(user_id=user.id, lesson_id=lesson.id, best_accuracy=accuracy))
        xp = XP["lesson"] + (XP["lesson_perfect"] if accuracy == 100 else 0)
    else:
        record.best_accuracy = max(record.best_accuracy, accuracy)
        record.times_completed += 1
        record.last_completed_at = datetime.now(timezone.utc)
        xp = XP["lesson_repeat"]
    award_xp(db, user, "lesson", xp)
    db.commit()

    # What's next now that this one is done?
    ordered = _ordered_lessons(db)
    statuses = lesson_statuses(ordered, set(_done_ids(db, user)), user.level)
    next_slug = next((l.slug for l in ordered if statuses[l.id] == "current"), None)
    return LessonCompleteOut(xp=xp, accuracy=accuracy, first_time=first_time, next_lesson=next_slug)


@router.get("/mistakes", response_model=list[ExerciseView])
def get_mistakes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items: list[ExerciseView] = []

    path_ids = _latest_wrong_ids(db, PathAttempt, user)[:MAX_MISTAKES_PER_SESSION]
    path_exercises = {ex.id: ex for ex in db.scalars(select(PathExercise).where(PathExercise.id.in_(path_ids)))}
    items += [_path_view(path_exercises[i]) for i in path_ids if i in path_exercises]

    # Grammar lesson exercises use the same shapes ("choice" and "fill").
    room = MAX_MISTAKES_PER_SESSION - len(items)
    grammar_ids = _latest_wrong_ids(db, ExerciseAttempt, user)[:max(room, 0)]
    grammar = {ex.id: ex for ex in db.scalars(select(GrammarExercise).where(GrammarExercise.id.in_(grammar_ids)))}
    items += [
        ExerciseView(source="grammar", id=ex.id, kind=ex.kind, prompt=ex.prompt, options=ex.options)
        for ex in (grammar[i] for i in grammar_ids if i in grammar)
    ]
    return items


@router.post("/mistakes/complete", response_model=XpAwarded)
def complete_mistakes(body: MistakesDoneIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    xp = award_xp(db, user, "mistakes", min(body.fixed, 10) * XP["mistake_fixed"])
    db.commit()
    return XpAwarded(xp=xp)
