"""
routers/practice.py — Listening and reading practice (Phase 6).

Endpoints (all need login, all start with /api/v1/practice):
  GET  /texts?kind=listening|reading   list texts + your best result
  GET  /texts/{slug}                    one text with its questions (answers hidden)
  POST /texts/{slug}/answers            check your answers
  GET  /dictation                       sentences for dictation (text hidden)
  POST /dictation/{sentence_id}         check what you typed after listening

Listening texts are read aloud by the BROWSER's voice (free, no audio files).
That means the browser needs the text; we just don't SHOW it until you answer.
"""

import re

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.gamification import XP, award_xp
from app.models import PracticeText, ReadAloudSentence, TextAttempt, User, UserWord, Word
from app.pronunciation import normalize_word, score_attempt
from app.schemas import (
    DictationIn,
    DictationResult,
    DictionaryWord,
    TextAnswersIn,
    TextDetail,
    TextQuestionOut,
    TextResult,
    TextSummary,
    WordResult,
)

router = APIRouter(prefix="/practice", tags=["practice"])


def _get_text(db: Session, slug: str) -> PracticeText:
    text = db.scalar(select(PracticeText).where(PracticeText.slug == slug))
    if text is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Text not found")
    return text


@router.get("/texts", response_model=list[TextSummary])
def list_texts(
    kind: str = Query(pattern="^(listening|reading)$"),  # Only these two values are allowed
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    texts = db.scalars(select(PracticeText).where(PracticeText.kind == kind).order_by(PracticeText.position)).all()
    best = dict(db.execute(
        select(TextAttempt.text_id, func.max(TextAttempt.correct))
        .where(TextAttempt.user_id == user.id)
        .group_by(TextAttempt.text_id)
    ).all())
    return [
        TextSummary(slug=t.slug, kind=t.kind, title=t.title, level=t.level,
                    question_count=len(t.questions), best_correct=best.get(t.id))
        for t in texts
    ]


@router.get("/texts/{slug}", response_model=TextDetail)
def get_text(slug: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    text = _get_text(db, slug)

    # Find which words in the text are in our vocabulary list, so readers can tap them.
    words_in_text = {normalize_word(w) for w in re.findall(r"[A-Za-z0-9'’]+", text.body)}
    dictionary = db.scalars(select(Word).where(Word.word.in_(words_in_text))).all()
    in_deck = set(db.scalars(select(UserWord.word_id).where(UserWord.user_id == user.id)))

    return TextDetail(
        slug=text.slug,
        kind=text.kind,
        title=text.title,
        level=text.level,
        body=text.body,
        # Only question + options. The "answer" field stays on the server.
        questions=[TextQuestionOut(question=q["question"], options=q["options"]) for q in text.questions],
        dictionary_words=[DictionaryWord(id=w.id, word=w.word, meaning=w.meaning, in_deck=w.id in in_deck) for w in dictionary],
    )


@router.post("/texts/{slug}/answers", response_model=TextResult)
def check_answers(slug: str, body: TextAnswersIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    text = _get_text(db, slug)
    if len(body.answers) != len(text.questions):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Please answer all {len(text.questions)} questions.")

    correct_answers = [q["answer"] for q in text.questions]
    # zip pairs them up: (your answer 1, right answer 1), (your answer 2, right answer 2), ...
    results = [given == right for given, right in zip(body.answers, correct_answers)]
    correct = sum(results)  # True counts as 1, False as 0

    # XP only for the first attempt at each text (otherwise you could just retry for points).
    tried_before = db.scalar(select(TextAttempt.id).where(
        TextAttempt.user_id == user.id, TextAttempt.text_id == text.id).limit(1))
    db.add(TextAttempt(user_id=user.id, text_id=text.id, correct=correct, total=len(results)))
    xp = 0 if tried_before else award_xp(db, user, text.kind, correct * XP["text_correct"])
    db.commit()

    return TextResult(correct=correct, total=len(results), results=results, correct_answers=correct_answers, xp=xp)


@router.get("/dictation", response_model=list[int])
def dictation_ids(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Just the ids. The browser asks for each sentence's audio text separately."""
    return list(db.scalars(select(ReadAloudSentence.id).order_by(ReadAloudSentence.level, ReadAloudSentence.id)))


@router.get("/dictation/{sentence_id}/audio-text")
def dictation_audio_text(sentence_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """
    The text for the browser's voice to read aloud. (A curious learner could peek at it in
    the browser's developer tools. That's fine: it's practice, not an exam.)
    """
    sentence = db.get(ReadAloudSentence, sentence_id)
    if sentence is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sentence not found")
    return {"id": sentence.id, "level": sentence.level, "text": sentence.text}


@router.post("/dictation/{sentence_id}", response_model=DictationResult)
def check_dictation(sentence_id: int, body: DictationIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sentence = db.get(ReadAloudSentence, sentence_id)
    if sentence is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sentence not found")
    # Same word-by-word comparison as read-aloud, but with what you TYPED.
    score, words = score_attempt(sentence.text, body.typed)
    xp = award_xp(db, user, "dictation", score // 20)
    db.commit()
    return DictationResult(
        score=score,
        words=[WordResult(word=w.word, status=w.status, heard=w.heard) for w in words],
        sentence=sentence.text,
        xp=xp,
    )
