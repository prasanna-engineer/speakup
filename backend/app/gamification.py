"""
gamification.py — XP (experience points), streaks, daily goals and badges.

XP
  Doing useful practice earns XP. Every award is saved as an XpEvent row, so
  "XP today", "XP this week" and streaks are just sums and counts over that table.

STREAK
  The number of days in a row (ending today, or yesterday if you haven't
  practised yet today) with at least one XP event.

BADGES
  Each badge has a rule: a small function that looks at your stats and says
  "earned" or "not yet". When you load your progress, any newly earned
  badges are saved with the time you earned them.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Conversation,
    ExerciseAttempt,
    GrammarExercise,
    GrammarLesson,
    ReadAloudAttempt,
    LessonCompletion,
    TextAttempt,
    User,
    UserBadge,
    UserWord,
    WritingSubmission,
    XpEvent,
)

# How much each activity is worth. One place, so it's easy to tune.
XP = {
    "review_good": 2,          # Flashcard you remembered
    "review_again": 1,         # Flashcard you forgot (you still practised!)
    "quiz_correct": 2,         # Per correct quiz answer
    "grammar_first_solve": 5,  # First time you answer an exercise correctly
    "sentence_check": 2,       # AI sentence checker
    "conversation": 20,        # Finishing a role-play conversation
    "text_correct": 3,         # Per correct listening/reading answer (first try of each text)
    "writing": 15,             # Submitting a piece of writing
    "placement": 10,           # Finishing the placement test
    "lesson": 10,              # Finishing a path lesson for the first time
    "lesson_perfect": 5,       # Bonus: no mistakes on the first try
    "lesson_repeat": 3,        # Doing a finished lesson again
    "mistake_fixed": 2,        # Per mistake fixed in mistakes practice (max 10 per session)
}


def award_xp(db: Session, user: User, source: str, amount: int) -> int:
    """Record XP for the user. The caller commits. Returns the amount (0 = nothing awarded)."""
    if amount <= 0:
        return 0
    db.add(XpEvent(user_id=user.id, amount=amount, source=source, day=date.today()))
    return amount


def xp_since(db: Session, user: User, since: date) -> int:
    return db.scalar(
        select(func.coalesce(func.sum(XpEvent.amount), 0)).where(XpEvent.user_id == user.id, XpEvent.day >= since)
    )


def total_xp(db: Session, user: User) -> int:
    return db.scalar(select(func.coalesce(func.sum(XpEvent.amount), 0)).where(XpEvent.user_id == user.id))


def week_start(today: date | None = None) -> date:
    """Monday of this week. weekday() is 0 for Monday ... 6 for Sunday."""
    today = today or date.today()
    return today - timedelta(days=today.weekday())


def current_streak(db: Session, user: User, today: date | None = None) -> int:
    today = today or date.today()
    days = set(db.scalars(select(XpEvent.day).where(XpEvent.user_id == user.id).distinct()))
    # If you haven't practised yet today, yesterday's streak still counts (you have until midnight).
    day = today if today in days else today - timedelta(days=1)
    streak = 0
    while day in days:
        streak += 1
        day -= timedelta(days=1)
    return streak


# ---------------------------------------------------------------------------
# Badges
# ---------------------------------------------------------------------------

@dataclass
class Stats:
    """Everything the badge rules need, gathered with a few database queries."""
    total_xp: int
    streak: int
    words_in_deck: int
    words_mastered: int
    lessons_completed: int
    perfect_read_aloud: bool
    conversations: int
    texts_completed: int
    writings: int
    path_lessons: int


@dataclass
class Badge:
    key: str
    name: str
    emoji: str
    description: str
    rule: Callable[[Stats], bool]  # A function that takes Stats and returns True when earned


BADGES = [
    Badge("first_steps", "First steps", "👣", "Earn your first XP.", lambda s: s.total_xp > 0),
    Badge("word_collector", "Word collector", "📚", "Add 10 words to your deck.", lambda s: s.words_in_deck >= 10),
    Badge("word_master", "Word master", "🧠", "Master 10 words (remember them for 3+ weeks).", lambda s: s.words_mastered >= 10),
    Badge("grammar_star", "Grammar star", "⭐", "Complete every exercise in a grammar lesson.", lambda s: s.lessons_completed >= 1),
    Badge("clear_speaker", "Clear speaker", "🎤", "Score 100% on a read-aloud sentence.", lambda s: s.perfect_read_aloud),
    Badge("chatterbox", "Chatterbox", "💬", "Finish 3 role-play conversations.", lambda s: s.conversations >= 3),
    Badge("good_listener", "Good listener", "🎧", "Complete 3 listening or reading texts.", lambda s: s.texts_completed >= 3),
    Badge("author", "Author", "✍️", "Submit 3 pieces of writing.", lambda s: s.writings >= 3),
    Badge("trailblazer", "Trailblazer", "🧭", "Finish 5 lessons on the learning path.", lambda s: s.path_lessons >= 5),
    Badge("on_fire", "On fire", "🔥", "Practise 3 days in a row.", lambda s: s.streak >= 3),
    Badge("unstoppable", "Unstoppable", "🏆", "Practise 7 days in a row.", lambda s: s.streak >= 7),
    Badge("xp_500", "High achiever", "💎", "Earn 500 XP in total.", lambda s: s.total_xp >= 500),
]
BADGES_BY_KEY = {b.key: b for b in BADGES}


def gather_stats(db: Session, user: User) -> Stats:
    def count(model, *conditions) -> int:
        return db.scalar(select(func.count()).select_from(model).where(model.user_id == user.id, *conditions)) or 0

    # A lesson is "completed" when every one of its exercises has a correct attempt.
    solved = set(db.scalars(select(ExerciseAttempt.exercise_id).where(
        ExerciseAttempt.user_id == user.id, ExerciseAttempt.is_correct.is_(True))))
    lessons_completed = 0
    for lesson_id, ex_ids in _exercise_ids_by_lesson(db).items():
        if ex_ids and ex_ids <= solved:  # <= on sets means "is a subset of"
            lessons_completed += 1

    return Stats(
        total_xp=total_xp(db, user),
        streak=current_streak(db, user),
        words_in_deck=count(UserWord),
        words_mastered=count(UserWord, UserWord.interval_days >= 21),
        lessons_completed=lessons_completed,
        perfect_read_aloud=count(ReadAloudAttempt, ReadAloudAttempt.score == 100) > 0,
        conversations=count(Conversation, Conversation.feedback.is_not(None)),
        texts_completed=db.scalar(
            select(func.count(func.distinct(TextAttempt.text_id))).where(TextAttempt.user_id == user.id)) or 0,
        writings=count(WritingSubmission),
        path_lessons=count(LessonCompletion),
    )


def _exercise_ids_by_lesson(db: Session) -> dict[int, set[int]]:
    result: dict[int, set[int]] = {lesson_id: set() for lesson_id in db.scalars(select(GrammarLesson.id))}
    for ex_id, lesson_id in db.execute(select(GrammarExercise.id, GrammarExercise.lesson_id)):
        result.setdefault(lesson_id, set()).add(ex_id)
    return result


def update_badges(db: Session, user: User) -> tuple[dict[str, UserBadge], list[str]]:
    """
    Save any badges the user has newly earned. The caller commits.
    Returns (all earned badges by key, keys of the ones earned just now).
    """
    earned = {b.badge_key: b for b in db.scalars(select(UserBadge).where(UserBadge.user_id == user.id))}
    stats = gather_stats(db, user)
    new_keys = []
    for badge in BADGES:
        if badge.key not in earned and badge.rule(stats):
            row = UserBadge(user_id=user.id, badge_key=badge.key)
            db.add(row)
            earned[badge.key] = row
            new_keys.append(badge.key)
    db.flush()  # Fills in earned_at for the new rows
    return earned, new_keys
