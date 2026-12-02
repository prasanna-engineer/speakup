"""
models.py — Our database tables, written as Python classes.

Each class = one table. Each attribute = one column.
SQLAlchemy turns these classes into real PostgreSQL tables.

Tables:
  users       — people who sign up
  words       — the vocabulary dictionary (same for everyone)
  user_words  — which words each user is learning, and when to review them next
"""

from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    """Current time in UTC. Servers should always store UTC, never local time."""
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"  # The real table name in PostgreSQL

    # Mapped[int] = the Python type. mapped_column(...) = column settings.
    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # Unique number for each row, auto-increments
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)  # unique: no two users share an email
    hashed_password: Mapped[str] = mapped_column(String(255))  # NEVER the real password — only its hash
    display_name: Mapped[str] = mapped_column(String(100))
    level: Mapped[str] = mapped_column(String(2), default="A1")  # CEFR level: A1, A2, B1, B2, C1
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    # A Python-only shortcut: user.words gives this user's UserWord rows.
    words: Mapped[list["UserWord"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Word(Base):
    __tablename__ = "words"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    word: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    meaning: Mapped[str] = mapped_column(Text)
    part_of_speech: Mapped[str] = mapped_column(String(30))  # noun, verb, adjective...
    ipa: Mapped[str] = mapped_column(String(100), default="")  # Pronunciation symbols, e.g. /ˈhæp.i/
    example: Mapped[str] = mapped_column(Text, default="")
    topic: Mapped[str] = mapped_column(String(50), index=True)  # index = faster searching by topic
    level: Mapped[str] = mapped_column(String(2), default="A1")


class UserWord(Base):
    """
    A word that one user is learning, plus their spaced-repetition progress.
    (See srs.py for what ease_factor, interval_days and repetitions mean.)
    """
    __tablename__ = "user_words"
    # Rule: a user can add the same word only once.
    __table_args__ = (UniqueConstraint("user_id", "word_id", name="uq_user_word"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # ForeignKey links this column to another table's id. ondelete=CASCADE: delete the user → delete their rows.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id", ondelete="CASCADE"), index=True)

    # Spaced repetition state
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    due_date: Mapped[date] = mapped_column(Date, default=date.today, index=True)

    # Simple statistics
    times_correct: Mapped[int] = mapped_column(Integer, default=0)
    times_wrong: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="words")
    word: Mapped[Word] = relationship()  # userword.word gives the Word row
