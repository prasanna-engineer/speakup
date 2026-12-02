"""
seed.py — Fill the database with starter vocabulary.

Run from the backend folder:   python -m app.seed

It's safe to run many times: words that already exist are skipped.
"""

import json
from pathlib import Path

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Word

# Path(__file__) = this file. .parent = its folder. / joins paths.
WORDS_FILE = Path(__file__).parent / "seed_data" / "words.json"


def seed_words() -> int:
    Base.metadata.create_all(bind=engine)  # Make sure the tables exist
    data = json.loads(WORDS_FILE.read_text(encoding="utf-8"))

    # `with` closes the session automatically at the end.
    with SessionLocal() as db:
        existing = set(db.scalars(select(Word.word)))
        new_words = [Word(**item) for item in data if item["word"] not in existing]
        db.add_all(new_words)
        db.commit()
        return len(new_words)


# This block runs only when you start the file directly (python -m app.seed),
# not when another file imports it.
if __name__ == "__main__":
    added = seed_words()
    print(f"Added {added} new words.")
