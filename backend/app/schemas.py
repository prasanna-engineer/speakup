"""
schemas.py — The SHAPE of data going in and out of the API.

models.py  = how data is stored in the database.
schemas.py = what JSON the frontend sends and receives.

Pydantic checks incoming JSON automatically. If the frontend sends a bad email
or a short password, FastAPI returns a clear 422 error before our code runs.
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Auth ----------

class RegisterIn(BaseModel):
    email: EmailStr  # Must look like a real email
    password: str = Field(min_length=8, max_length=72)  # bcrypt only uses the first 72 bytes
    display_name: str = Field(min_length=1, max_length=100)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    # from_attributes=True lets Pydantic read from a SQLAlchemy object (user.email etc.)
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    level: str
    # Notice: no password here. We never send it back.


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Vocabulary ----------

class WordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    word: str
    meaning: str
    part_of_speech: str
    ipa: str
    example: str
    topic: str
    level: str


class WordWithStatus(WordOut):
    """A word plus whether the current user is already learning it."""
    is_learning: bool = False


class TopicOut(BaseModel):
    topic: str
    total: int     # How many words this topic has
    learning: int  # How many of them the user has added


class ReviewCard(BaseModel):
    """One flashcard for the review screen."""
    word: WordOut
    repetitions: int
    interval_days: int
    due_date: date


class ReviewIn(BaseModel):
    # How well did you remember? 0 = forgot completely ... 5 = perfect.
    # ge = "greater than or equal", le = "less than or equal"
    quality: int = Field(ge=0, le=5)


class ReviewResult(BaseModel):
    word_id: int
    next_due_date: date
    interval_days: int
    ease_factor: float


class StatsOut(BaseModel):
    learning: int   # Words added to your deck
    due_today: int  # Words waiting for review
    mastered: int   # Words with a review gap of 21+ days
    total_words: int


class QuizQuestion(BaseModel):
    word_id: int
    word: str
    options: list[str]  # 4 meanings to choose from
    answer_index: int   # Which option is correct (0–3)


# ---------- Grammar (Phase 3) ----------

class LessonSummary(BaseModel):
    """One row in the lesson list."""
    slug: str
    title: str
    level: str
    summary: str
    total_exercises: int
    solved_exercises: int  # How many this user has answered correctly at least once


class CommonMistake(BaseModel):
    wrong: str
    right: str
    why: str


class ExerciseOut(BaseModel):
    """A question as the browser sees it. Notice: NO `answer` field, so nobody can peek."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str  # "choice" or "fill"
    prompt: str
    options: list[str]


class LessonDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    level: str
    summary: str
    explanation: str
    examples: list[str]
    common_mistakes: list[CommonMistake]
    exercises: list[ExerciseOut]


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=200)


class AnswerResult(BaseModel):
    correct: bool
    correct_answer: str  # Shown after answering, so the learner can see the right one
    explanation: str


# ---------- AI sentence checker ----------

class SentenceIn(BaseModel):
    sentence: str = Field(min_length=2, max_length=500)


class Mistake(BaseModel):
    original: str     # The wrong part, copied from the learner's sentence
    correction: str   # What it should be
    explanation: str  # A short, simple reason


class SentenceCheck(BaseModel):
    """
    What the AI must return. We give this exact shape to Claude, and the SDK
    checks the answer matches it before our code sees it.
    """
    is_correct: bool
    corrected_sentence: str
    mistakes: list[Mistake]
    tip: str  # One friendly tip to help the learner improve
