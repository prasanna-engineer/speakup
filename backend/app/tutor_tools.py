"""
tutor_tools.py — The "tools" the AI tutor agent is allowed to use.

An AI agent = an AI that can choose ACTIONS. Claude can't touch our database
itself. Instead we describe some tools (name, what it does, what inputs it
takes), Claude asks us to run one, WE run the Python function below, and we
send Claude the result. (The loop that does this is ai.py → run_tutor.)

Safety rules for every tool:
  - It only sees the LOGGED-IN user's data (we pass `user` in; Claude can't choose it).
  - Inputs from Claude are checked before use (Claude can make mistakes too).
  - Only add_words_to_deck changes anything, and only by adding to your own deck.
"""

import json
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Conversation,
    ExerciseAttempt,
    GrammarLesson,
    ReadAloudAttempt,
    ReadAloudSentence,
    Scenario,
    User,
    UserWord,
    Word,
)

LEVELS = ["A1", "A2", "B1", "B2", "C1"]
MAX_WORDS_PER_ADD = 10


# ---------------------------------------------------------------------------
# Tool descriptions for Claude (a JSON schema says what inputs each tool takes).
# "strict": True makes the API guarantee Claude's inputs match the schema exactly.
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS = [
    {
        "name": "get_my_progress",
        "description": (
            "Get the learner's current progress across the whole app: vocabulary deck stats and the words "
            "they get wrong most, grammar lesson progress, read-aloud scores, and conversation practice scores. "
            "Call this first whenever you need to know what the learner should practise."
        ),
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "find_words",
        "description": (
            "Search the app's vocabulary list. Filter by topic and/or CEFR level (use null for no filter). "
            "Set only_new to true to exclude words already in the learner's review deck. "
            "Returns up to 15 words with their ids, plus the list of available topics."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {"type": ["string", "null"], "description": "Topic slug, e.g. 'travel', or null"},
                "level": {"type": ["string", "null"], "description": "CEFR level (A1, A2, B1, B2 or C1), or null"},
                "only_new": {"type": "boolean"},
            },
            "required": ["topic", "level", "only_new"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_words_to_deck",
        "description": (
            f"Add words to the learner's spaced-repetition review deck, by word id (from find_words). "
            f"At most {MAX_WORDS_PER_ADD} words per call. Only do this when the learner asked for it or clearly agreed."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"word_ids": {"type": "array", "items": {"type": "integer"}}},
            "required": ["word_ids"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_grammar_lessons",
        "description": "List all grammar lessons with their level, summary, the learner's progress, and the page link.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "list_speaking_scenarios",
        "description": "List the role-play conversation scenarios the learner can practise on the Speaking page.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
]


# ---------------------------------------------------------------------------
# The tool functions. Each returns a plain dict (it becomes JSON for Claude).
# ---------------------------------------------------------------------------

def get_my_progress(db: Session, user: User) -> dict:
    def count(*conditions) -> int:
        return db.scalar(select(func.count(UserWord.id)).where(UserWord.user_id == user.id, *conditions)) or 0

    # The 5 words this user got wrong most often
    hardest = db.execute(
        select(Word.word, UserWord.times_wrong, UserWord.times_correct)
        .join(UserWord, UserWord.word_id == Word.id)
        .where(UserWord.user_id == user.id, UserWord.times_wrong > 0)
        .order_by(UserWord.times_wrong.desc())
        .limit(5)
    ).all()

    lessons = db.scalars(select(GrammarLesson).options(selectinload(GrammarLesson.exercises)).order_by(GrammarLesson.position)).all()
    solved = set(db.scalars(select(ExerciseAttempt.exercise_id).where(
        ExerciseAttempt.user_id == user.id, ExerciseAttempt.is_correct.is_(True))))

    # Best read-aloud score per sentence, lowest first (those need the most practice)
    best_scores = db.execute(
        select(ReadAloudSentence.text, func.max(ReadAloudAttempt.score).label("best"))
        .join(ReadAloudAttempt, ReadAloudAttempt.sentence_id == ReadAloudSentence.id)
        .where(ReadAloudAttempt.user_id == user.id)
        .group_by(ReadAloudSentence.id, ReadAloudSentence.text)
        .order_by("best")
    ).all()

    finished = db.scalars(
        select(Conversation).options(selectinload(Conversation.scenario))
        .where(Conversation.user_id == user.id, Conversation.feedback.is_not(None))
        .order_by(Conversation.finished_at.desc())
        .limit(5)
    ).all()

    return {
        "today": date.today().isoformat(),
        "level": user.level,
        "vocabulary": {
            "words_in_deck": count(),
            "due_for_review_today": count(UserWord.due_date <= date.today()),
            "mastered": count(UserWord.interval_days >= 21),
            "total_words_in_app": db.scalar(select(func.count(Word.id))) or 0,
            "hardest_words": [{"word": w, "times_wrong": wrong, "times_correct": right} for w, wrong, right in hardest],
        },
        "grammar": [
            {
                "lesson": lesson.title,
                "level": lesson.level,
                "solved": sum(1 for ex in lesson.exercises if ex.id in solved),
                "total": len(lesson.exercises),
            }
            for lesson in lessons
        ],
        "read_aloud": {
            "sentences_tried": len(best_scores),
            "lowest_best_scores": [{"sentence": t, "best_score": s} for t, s in best_scores[:3]],
        },
        "recent_conversations": [
            {
                "scenario": c.scenario.title,
                "grammar": c.feedback["grammar_score"],
                "vocabulary": c.feedback["vocabulary_score"],
                "fluency": c.feedback["fluency_score"],
                "goal_achieved": c.feedback["goal_achieved"],
            }
            for c in finished
        ],
    }


def find_words(db: Session, user: User, topic: str | None, level: str | None, only_new: bool) -> dict:
    in_deck = set(db.scalars(select(UserWord.word_id).where(UserWord.user_id == user.id)))
    query = select(Word).order_by(Word.level, Word.word)
    if topic:
        query = query.where(Word.topic == topic)
    if level in LEVELS:
        query = query.where(Word.level == level)
    words = [w for w in db.scalars(query) if not (only_new and w.id in in_deck)][:15]
    return {
        "words": [
            {"id": w.id, "word": w.word, "meaning": w.meaning, "level": w.level, "topic": w.topic, "in_deck": w.id in in_deck}
            for w in words
        ],
        "available_topics": list(db.scalars(select(Word.topic).distinct().order_by(Word.topic))),
    }


def add_words_to_deck(db: Session, user: User, word_ids: list[int]) -> dict:
    # Check Claude's input: unique ids, and not too many.
    ids = list(dict.fromkeys(word_ids))  # Removes duplicates, keeps the order
    if not ids:
        raise ToolInputError("word_ids is empty.")
    if len(ids) > MAX_WORDS_PER_ADD:
        raise ToolInputError(f"At most {MAX_WORDS_PER_ADD} words per call.")

    words = {w.id: w for w in db.scalars(select(Word).where(Word.id.in_(ids)))}
    already = set(db.scalars(select(UserWord.word_id).where(UserWord.user_id == user.id, UserWord.word_id.in_(ids))))

    added = []
    for wid in ids:
        if wid in words and wid not in already:
            db.add(UserWord(user_id=user.id, word_id=wid, due_date=date.today()))
            added.append(words[wid].word)
    db.commit()
    return {
        "added": added,
        "already_in_deck": [words[i].word for i in ids if i in already],
        "unknown_ids": [i for i in ids if i not in words],
        "review_page": "/review",
    }


def list_grammar_lessons(db: Session, user: User) -> dict:
    lessons = db.scalars(select(GrammarLesson).options(selectinload(GrammarLesson.exercises)).order_by(GrammarLesson.position)).all()
    solved = set(db.scalars(select(ExerciseAttempt.exercise_id).where(
        ExerciseAttempt.user_id == user.id, ExerciseAttempt.is_correct.is_(True))))
    return {
        "lessons": [
            {
                "title": lesson.title,
                "level": lesson.level,
                "summary": lesson.summary,
                "solved": sum(1 for ex in lesson.exercises if ex.id in solved),
                "total": len(lesson.exercises),
                "link": f"/grammar/{lesson.slug}",
            }
            for lesson in lessons
        ],
        "sentence_checker_link": "/grammar/check",
    }


def list_speaking_scenarios(db: Session, user: User) -> dict:
    scenarios = db.scalars(select(Scenario).order_by(Scenario.position)).all()
    return {
        "scenarios": [{"title": s.title, "level": s.level, "goal": s.goal} for s in scenarios],
        "speaking_page_link": "/speaking",
        "read_aloud_link": "/speaking/read",
    }


# ---------------------------------------------------------------------------
# Running a tool by name
# ---------------------------------------------------------------------------

class ToolInputError(Exception):
    """Claude sent an input we can't use. We tell Claude, so it can try again."""


# Maps each tool name to its function.
TOOLS = {
    "get_my_progress": get_my_progress,
    "find_words": find_words,
    "add_words_to_deck": add_words_to_deck,
    "list_grammar_lessons": list_grammar_lessons,
    "list_speaking_scenarios": list_speaking_scenarios,
}


def run_tool(db: Session, user: User, name: str, tool_input: dict) -> tuple[str, bool]:
    """
    Run one tool. Returns (result as a JSON string, is_error).
    Errors are returned to Claude (not raised), so it can correct itself.
    """
    func_ = TOOLS.get(name)
    if func_ is None:
        return json.dumps({"error": f"Unknown tool: {name}"}), True
    try:
        # **tool_input spreads {"topic": "travel", ...} into topic="travel", ...
        result = func_(db, user, **tool_input)
    except (ToolInputError, TypeError) as e:  # TypeError = wrong/missing inputs
        return json.dumps({"error": str(e)}), True
    return json.dumps(result), False
