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
  xp_events, user_badges — points, streaks and badges (Phase 5)
  practice_texts, text_attempts — listening passages and reading articles (Phase 6)
  writing_prompts, writing_submissions — writing practice with AI feedback (Phase 6)
  password_reset_tokens — "forgot password" links
  path_units, path_lessons, path_exercises — the guided learning path
  path_attempts, lesson_completions — answers and finished lessons on the path
"""

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.sql.expression import false as sql_false, true as sql_true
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
    # NEVER the real password — only its hash. None for accounts that only use Google sign-in.
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Google's permanent id for this person (the "sub" claim). Unique when set.
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100))
    level: Mapped[str] = mapped_column(String(2), default="A1")  # CEFR level: A1, A2, B1, B2, C1
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    # Added in Phase 5. server_default = the value the DATABASE gives rows that already exist.
    daily_goal_xp: Mapped[int] = mapped_column(Integer, default=30, server_default="30")
    placement_done: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sql_false())
    show_on_leaderboard: Mapped[bool] = mapped_column(Boolean, default=True, server_default=sql_true())
    # Goes up by 1 when the password changes, which makes all older login tokens invalid.
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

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


# ---------------------------------------------------------------------------
# Points, streaks and badges (Phase 5)
# ---------------------------------------------------------------------------

class XpEvent(Base):
    """One time a user earned XP (experience points), e.g. +2 for a flashcard."""
    __tablename__ = "xp_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    amount: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(50))  # What earned it, e.g. "review", "grammar"
    day: Mapped[date] = mapped_column(Date, index=True, default=date.today)  # For streaks and "today"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class UserBadge(Base):
    """A badge a user has earned. Which badges exist is defined in gamification.py."""
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "badge_key", name="uq_user_badge"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    badge_key: Mapped[str] = mapped_column(String(50))
    earned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


# ---------------------------------------------------------------------------
# Listening, reading and writing (Phase 6)
# ---------------------------------------------------------------------------

class PracticeText(Base):
    """
    A text with comprehension questions.
      kind="listening" → the browser reads it aloud; the text is shown only after answering
      kind="reading"   → an article to read
    questions = [{"question": "...", "options": ["...", ...], "answer": 2}, ...]
    """
    __tablename__ = "practice_texts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(String(200))
    level: Mapped[str] = mapped_column(String(2))
    body: Mapped[str] = mapped_column(Text)
    questions: Mapped[list] = mapped_column(JSON, default=list)
    position: Mapped[int] = mapped_column(Integer, default=0)


class TextAttempt(Base):
    __tablename__ = "text_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    text_id: Mapped[int] = mapped_column(ForeignKey("practice_texts.id", ondelete="CASCADE"), index=True)
    correct: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class WritingPrompt(Base):
    __tablename__ = "writing_prompts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    level: Mapped[str] = mapped_column(String(2))
    prompt: Mapped[str] = mapped_column(Text)    # The task, e.g. "Describe your morning routine."
    min_words: Mapped[int] = mapped_column(Integer)
    max_words: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer, default=0)


class WritingSubmission(Base):
    __tablename__ = "writing_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    prompt_id: Mapped[int] = mapped_column(ForeignKey("writing_prompts.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text)
    feedback: Mapped[dict] = mapped_column(JSON)  # The AI's WritingFeedback, as JSON
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    prompt: Mapped[WritingPrompt] = relationship()



# ---------------------------------------------------------------------------
# Password reset (account basics)
# ---------------------------------------------------------------------------

class PasswordResetToken(Base):
    """One "forgot password" link. We store only a hash of the token (see security.py)."""
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


# ---------------------------------------------------------------------------
# Guided learning path: units → lessons → exercises
# ---------------------------------------------------------------------------

class PathUnit(Base):
    __tablename__ = "path_units"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(2))
    position: Mapped[int] = mapped_column(Integer)

    lessons: Mapped[list["PathLesson"]] = relationship(
        back_populates="unit", cascade="all, delete-orphan", order_by="PathLesson.position"
    )


class PathLesson(Base):
    __tablename__ = "path_lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("path_units.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(Integer)

    unit: Mapped[PathUnit] = relationship(back_populates="lessons")
    exercises: Mapped[list["PathExercise"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="PathExercise.position"
    )


class PathExercise(Base):
    """
    One step in a lesson. `kind` says how it works; `data` holds what that kind needs
    (see lessons.py for every kind and its data). Keeping the details in one JSON
    column means new exercise kinds don't need new database columns.
    """
    __tablename__ = "path_exercises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("path_lessons.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))
    data: Mapped[dict] = mapped_column(JSON)

    lesson: Mapped[PathLesson] = relationship(back_populates="exercises")


class PathAttempt(Base):
    """Every answer on the path. The LATEST attempt per exercise decides if it's a 'mistake'."""
    __tablename__ = "path_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("path_exercises.id", ondelete="CASCADE"), index=True)
    is_correct: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LessonCompletion(Base):
    __tablename__ = "lesson_completions"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_lesson_completion"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("path_lessons.id", ondelete="CASCADE"), index=True)
    best_accuracy: Mapped[int] = mapped_column(Integer)  # 0–100
    times_completed: Mapped[int] = mapped_column(Integer, default=1)
    last_completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
