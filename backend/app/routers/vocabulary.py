"""
routers/vocabulary.py — Everything about learning words.

Endpoints (all need login, all start with /api/v1/vocabulary):
  GET  /topics                 list topics and your progress in each
  GET  /words?topic=travel     list words (optionally filtered by topic)
  POST /words/{id}/learn       add a word to your review deck
  GET  /review                 flashcards that are due today
  POST /review/{word_id}       send how well you remembered a card
  GET  /stats                  numbers for the dashboard
  GET  /quiz?topic=travel      multiple-choice questions
"""

import random
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.gamification import XP, award_xp
from app.deps import get_current_user
from app.models import User, UserWord, Word
from app.schemas import (
    QuizQuestion,
    QuizResultIn,
    ReviewCard,
    ReviewIn,
    ReviewResult,
    StatsOut,
    TopicOut,
    WordOut,
    WordWithStatus,
    XpAwarded,
)
from app.srs import SrsState, review

router = APIRouter(prefix="/vocabulary", tags=["vocabulary"])

MASTERED_INTERVAL_DAYS = 21  # Remembered well enough to wait 3+ weeks = "mastered"


def _learning_ids(db: Session, user: User) -> set[int]:
    """The ids of all words this user has added to their deck. (_ = helper used only in this file.)"""
    return set(db.scalars(select(UserWord.word_id).where(UserWord.user_id == user.id)))


@router.get("/topics", response_model=list[TopicOut])
def list_topics(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # SQL:  SELECT topic, COUNT(id) FROM words GROUP BY topic ORDER BY topic
    rows = db.execute(select(Word.topic, func.count(Word.id)).group_by(Word.topic).order_by(Word.topic)).all()

    # SQL: how many words per topic this user is learning (JOIN connects the two tables)
    learning_rows = db.execute(
        select(Word.topic, func.count(UserWord.id))
        .join(UserWord, UserWord.word_id == Word.id)
        .where(UserWord.user_id == user.id)
        .group_by(Word.topic)
    ).all()
    learning = dict(learning_rows)  # {"travel": 3, "work": 1}

    return [TopicOut(topic=t, total=n, learning=learning.get(t, 0)) for t, n in rows]


@router.get("/words", response_model=list[WordWithStatus])
def list_words(
    topic: str | None = None,  # Optional ?topic=... in the URL
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Word).order_by(Word.level, Word.word)
    if topic:
        query = query.where(Word.topic == topic)

    words = db.scalars(query).all()
    learning = _learning_ids(db, user)

    # model_dump() turns a Pydantic object into a dict; ** spreads it into keyword arguments.
    return [
        WordWithStatus(**WordOut.model_validate(w).model_dump(), is_learning=w.id in learning)
        for w in words
    ]


@router.post("/words/{word_id}/learn", status_code=status.HTTP_201_CREATED)
def learn_word(word_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.get(Word, word_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Word not found")

    already = db.scalar(
        select(UserWord).where(UserWord.user_id == user.id, UserWord.word_id == word_id)
    )
    if already:
        return {"status": "already_learning"}

    # due_date = today, so it shows up in Review immediately.
    db.add(UserWord(user_id=user.id, word_id=word_id, due_date=date.today()))
    db.commit()
    return {"status": "added"}


@router.get("/review", response_model=list[ReviewCard])
def due_cards(
    limit: int = Query(20, ge=1, le=100),  # ?limit=20 by default, between 1 and 100
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = db.scalars(
        select(UserWord)
        .options(joinedload(UserWord.word))  # Load the Word in the same query (faster)
        .where(UserWord.user_id == user.id, UserWord.due_date <= date.today())
        .order_by(UserWord.due_date)  # Oldest-due first
        .limit(limit)
    ).all()

    return [
        ReviewCard(
            word=WordOut.model_validate(uw.word),
            repetitions=uw.repetitions,
            interval_days=uw.interval_days,
            due_date=uw.due_date,
        )
        for uw in rows
    ]


@router.post("/review/{word_id}", response_model=ReviewResult)
def submit_review(
    word_id: int,
    body: ReviewIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    uw = db.scalar(select(UserWord).where(UserWord.user_id == user.id, UserWord.word_id == word_id))
    if uw is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This word is not in your deck")

    # 1. Run the SM-2 math (srs.py)
    new = review(SrsState(uw.ease_factor, uw.interval_days, uw.repetitions), body.quality)

    # 2. Save the new state
    uw.ease_factor = new.ease_factor
    uw.interval_days = new.interval_days
    uw.repetitions = new.repetitions
    uw.due_date = date.today() + timedelta(days=new.interval_days)
    uw.last_reviewed_at = datetime.now(timezone.utc)
    if body.quality >= 3:
        uw.times_correct += 1
        award_xp(db, user, "review", XP["review_good"])
    else:
        uw.times_wrong += 1
        award_xp(db, user, "review", XP["review_again"])
    db.commit()  # SQLAlchemy notices which fields changed and UPDATEs only those

    return ReviewResult(
        word_id=word_id,
        next_due_date=uw.due_date,
        interval_days=uw.interval_days,
        ease_factor=uw.ease_factor,
    )


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # A small helper so each count below is one readable line.
    def count(*conditions) -> int:
        return db.scalar(select(func.count(UserWord.id)).where(UserWord.user_id == user.id, *conditions)) or 0

    return StatsOut(
        learning=count(),
        due_today=count(UserWord.due_date <= date.today()),
        mastered=count(UserWord.interval_days >= MASTERED_INTERVAL_DAYS),
        total_words=db.scalar(select(func.count(Word.id))) or 0,
    )


@router.get("/quiz", response_model=list[QuizQuestion])
def quiz(
    topic: str | None = None,
    count: int = Query(10, ge=1, le=30),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Word)
    if topic:
        query = query.where(Word.topic == topic)
    words = list(db.scalars(query).all())
    if len(words) < 4:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Not enough words for a quiz yet")

    # Wrong answers can come from any topic, so a small topic still gets 4 options.
    all_meanings = list(db.scalars(select(Word.meaning)).all())

    questions = []
    for w in random.sample(words, min(count, len(words))):  # Pick random words, no repeats
        wrong = random.sample([m for m in all_meanings if m != w.meaning], 3)
        options = wrong + [w.meaning]
        random.shuffle(options)
        questions.append(
            QuizQuestion(word_id=w.id, word=w.word, options=options, answer_index=options.index(w.meaning))
        )
    return questions


@router.post("/quiz/result", response_model=XpAwarded)
def quiz_result(body: QuizResultIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The quiz is marked in the browser; at the end it reports the score here to earn XP."""
    correct = min(body.correct, body.total)  # Can't get more right than there were questions
    xp = award_xp(db, user, "quiz", correct * XP["quiz_correct"])
    db.commit()
    return XpAwarded(xp=xp)
