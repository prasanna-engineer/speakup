"""
seed.py — Fill the database with starter content (words, grammar, speaking,
listening, reading and writing).

Run from the backend folder:   alembic upgrade head   (once, to create the tables)
                                python -m app.seed

It's safe to run many times: anything that already exists is skipped.
"""

import json
from pathlib import Path

from sqlalchemy import select

from app.database import SessionLocal
from app.models import PathExercise, PathLesson, PathUnit, GrammarExercise, GrammarLesson, PracticeText, ReadAloudSentence, Scenario, Word, WritingPrompt

# Path(__file__) = this file. .parent = its folder. / joins paths.
DATA_DIR = Path(__file__).parent / "seed_data"


def seed_words(db) -> int:
    data = json.loads((DATA_DIR / "words.json").read_text(encoding="utf-8"))
    existing = set(db.scalars(select(Word.word)))
    new_words = [Word(**item) for item in data if item["word"] not in existing]
    db.add_all(new_words)
    return len(new_words)


def seed_grammar(db) -> int:
    data = json.loads((DATA_DIR / "grammar_lessons.json").read_text(encoding="utf-8"))
    existing = set(db.scalars(select(GrammarLesson.slug)))
    added = 0
    for item in data:
        if item["slug"] in existing:
            continue
        # .pop removes "exercises" from the dict, so the rest matches GrammarLesson's columns.
        exercises = item.pop("exercises")
        lesson = GrammarLesson(**item)
        # enumerate gives (0, first), (1, second)... so each exercise gets its position.
        lesson.exercises = [GrammarExercise(position=i, **ex) for i, ex in enumerate(exercises)]
        db.add(lesson)  # Adding the lesson also adds its exercises (thanks to the relationship)
        added += 1
    return added


def seed_read_aloud(db) -> int:
    data = json.loads((DATA_DIR / "read_aloud.json").read_text(encoding="utf-8"))
    existing = set(db.scalars(select(ReadAloudSentence.text)))
    new = [ReadAloudSentence(**item) for item in data if item["text"] not in existing]
    db.add_all(new)
    return len(new)


def seed_scenarios(db) -> int:
    data = json.loads((DATA_DIR / "scenarios.json").read_text(encoding="utf-8"))
    existing = set(db.scalars(select(Scenario.slug)))
    new = [Scenario(**item) for item in data if item["slug"] not in existing]
    db.add_all(new)
    return len(new)


def seed_by_slug(db, model, filename: str) -> int:
    """Generic helper: add rows from a JSON file, skipping slugs that already exist."""
    data = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
    existing = set(db.scalars(select(model.slug)))
    new = [model(**item) for item in data if item["slug"] not in existing]
    db.add_all(new)
    return len(new)


def seed_path(db) -> int:
    """Units → lessons → exercises from path.json. Skips units that already exist."""
    data = json.loads((DATA_DIR / "path.json").read_text(encoding="utf-8"))
    existing = set(db.scalars(select(PathUnit.slug)))
    added = 0
    for u in data:
        if u["slug"] in existing:
            continue
        unit = PathUnit(slug=u["slug"], title=u["title"], level=u["level"], position=u["position"], description=u["description"])
        for li, l in enumerate(u["lessons"]):
            lesson = PathLesson(slug=l["slug"], title=l["title"], position=li)
            # Everything except "kind" goes into the JSON data column.
            lesson.exercises = [
                PathExercise(position=ei, kind=ex["kind"], data={k: v for k, v in ex.items() if k != "kind"})
                for ei, ex in enumerate(l["exercises"])
            ]
            unit.lessons.append(lesson)
        db.add(unit)
        added += 1
    return added


def run() -> None:
    # The tables must already exist: run `alembic upgrade head` first.
    # `with` closes the session automatically at the end.
    with SessionLocal() as db:
        counts = {
            "words": seed_words(db),
            "grammar lessons": seed_grammar(db),
            "read-aloud sentences": seed_read_aloud(db),
            "conversation scenarios": seed_scenarios(db),
            "listening/reading texts": seed_by_slug(db, PracticeText, "practice_texts.json"),
            "writing prompts": seed_by_slug(db, WritingPrompt, "writing_prompts.json"),
            "learning path units": seed_path(db),
        }
        db.commit()
    # Prints e.g. "Added: 0 words, 0 grammar lessons, 18 read-aloud sentences, 6 conversation scenarios"
    print("Added: " + ", ".join(f"{n} {name}" for name, n in counts.items()))


# This block runs only when you start the file directly (python -m app.seed),
# not when another file imports it.
if __name__ == "__main__":
    run()
