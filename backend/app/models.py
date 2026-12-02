"""
models.py — Our database tables, written as Python classes.

Each class = one table. Each attribute = one column.
SQLAlchemy turns these classes into real PostgreSQL tables.

Tables:
  users       — people who sign up
  words       — the vocabulary dictionary (same for everyone)
  user_words  — which words each user is learning, and when to review them next
  grammar_lessons    — grammar topics with explanations (same for everyone)
  grammar_exercises  — practice questions that belong to a lesson
  exercise_attempts  — every answer a user submits (so we can show progress)
  read_aloud_*       — sentences to read aloud, and each attempt's score
  scenarios          — role-play situations for the AI conversation partner
  conversations, conversation_messages — each chat and its messages
  tutor_conversations, tutor_messages — chats with the AI tutor agent
"""

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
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


# ---------------------------------------------------------------------------
# Grammar (Phase 3)
# ---------------------------------------------------------------------------

class GrammarLesson(Base):
    __tablename__ = "grammar_lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)  # URL-friendly name, e.g. "present-simple"
    title: Mapped[str] = mapped_column(String(200))
    level: Mapped[str] = mapped_column(String(2), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)  # Order lessons are shown in
    summary: Mapped[str] = mapped_column(Text)       # One-line description for the lesson list
    explanation: Mapped[str] = mapped_column(Text)   # The main teaching text
    # JSON columns store Python lists/dicts directly. Works in PostgreSQL and SQLite.
    examples: Mapped[list] = mapped_column(JSON, default=list)          # ["I work in a bank.", ...]
    common_mistakes: Mapped[list] = mapped_column(JSON, default=list)   # [{"wrong": ..., "right": ..., "why": ...}]

    # lesson.exercises gives its exercises, already sorted by position.
    exercises: Mapped[list["GrammarExercise"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="GrammarExercise.position"
    )


class GrammarExercise(Base):
    """
    One practice question. Two kinds:
      "choice" — pick one of `options`
      "fill"   — type the missing word(s) for the ___ in `prompt`
    """
    __tablename__ = "grammar_exercises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("grammar_lessons.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String(20))
    prompt: Mapped[str] = mapped_column(Text)
    options: Mapped[list] = mapped_column(JSON, default=list)  # Empty for "fill"
    answer: Mapped[str] = mapped_column(String(200))           # NEVER sent to the browser before answering
    explanation: Mapped[str] = mapped_column(Text, default="")

    lesson: Mapped[GrammarLesson] = relationship(back_populates="exercises")


class ExerciseAttempt(Base):
    __tablename__ = "exercise_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("grammar_exercises.id", ondelete="CASCADE"), index=True)
    given_answer: Mapped[str] = mapped_column(String(200))
    is_correct: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


# ---------------------------------------------------------------------------
# Speaking (Phase 4)
# ---------------------------------------------------------------------------

class ReadAloudSentence(Base):
    """A sentence for read-aloud practice (same for everyone)."""
    __tablename__ = "read_aloud_sentences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(Text, unique=True)
    level: Mapped[str] = mapped_column(String(2), index=True)
    focus: Mapped[str] = mapped_column(String(200), default="")  # What to pay attention to, e.g. "the 'th' sound"


class ReadAloudAttempt(Base):
    __tablename__ = "read_aloud_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    sentence_id: Mapped[int] = mapped_column(ForeignKey("read_aloud_sentences.id", ondelete="CASCADE"), index=True)
    transcript: Mapped[str] = mapped_column(Text)  # What the speech recogniser heard
    score: Mapped[int] = mapped_column(Integer)    # 0–100
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Scenario(Base):
    """A role-play situation for the AI conversation partner."""
    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(2))
    ai_role: Mapped[str] = mapped_column(String(200))    # Who the AI plays, e.g. "a waiter at a busy café"
    user_role: Mapped[str] = mapped_column(String(200))  # Who the learner plays
    goal: Mapped[str] = mapped_column(Text)              # What the learner should try to do
    opening_line: Mapped[str] = mapped_column(Text)      # The AI's first message (no AI call needed)
    position: Mapped[int] = mapped_column(Integer, default=0)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    feedback: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # Filled in when the learner finishes

    scenario: Mapped[Scenario] = relationship()
    messages: Mapped[list["ConversationMessage"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="ConversationMessage.id"
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20))  # "user" (the learner) or "assistant" (the AI)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")


# ---------------------------------------------------------------------------
# AI Tutor agent (Phase 4.5)
# ---------------------------------------------------------------------------

class TutorConversation(Base):
    """
    One chat with the AI tutor.

    api_messages stores the conversation EXACTLY as the Claude API saw it,
    including tool calls, tool results and the model's (hidden) thinking blocks.
    We only ever ADD to it, never edit it: the API checks that earlier turns
    haven't changed. (See ai.py → run_tutor.)
    """
    __tablename__ = "tutor_conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    api_messages: Mapped[list] = mapped_column(JSON, default=list)

    # The simple version we show on screen: just the words, plus which tools were used.
    messages: Mapped[list["TutorMessage"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="TutorMessage.id"
    )


class TutorMessage(Base):
    __tablename__ = "tutor_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("tutor_conversations.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20))  # "user" or "assistant"
    content: Mapped[str] = mapped_column(Text)
    tools_used: Mapped[list] = mapped_column(JSON, default=list)  # e.g. ["get_my_progress", "add_words_to_deck"]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    conversation: Mapped[TutorConversation] = relationship(back_populates="messages")
