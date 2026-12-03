"""
schemas.py — The SHAPE of data going in and out of the API.

models.py  = how data is stored in the database.
schemas.py = what JSON the frontend sends and receives.

Pydantic checks incoming JSON automatically. If the frontend sends a bad email
or a short password, FastAPI returns a clear 422 error before our code runs.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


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
    daily_goal_xp: int
    placement_done: bool
    show_on_leaderboard: bool
    # Notice: no password here. We never send it back.


class ProfileUpdate(BaseModel):
    """Fields a user may change about themselves. None = "leave it as it is"."""
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    level: Literal["A1", "A2", "B1", "B2", "C1"] | None = None  # Literal = only these exact values
    daily_goal_xp: int | None = Field(default=None, ge=10, le=500)
    show_on_leaderboard: bool | None = None


class GoogleLoginIn(BaseModel):
    credential: str = Field(min_length=20, max_length=5000)  # Google's ID token from the sign-in button


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=72)


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=8, max_length=72)


class DeleteAccountIn(BaseModel):
    password: str  # Asked again, so nobody can delete your account from an open laptop


class MessageOut(BaseModel):
    message: str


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


# ---------- Speaking (Phase 4) ----------

class ReadAloudSentenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    level: str
    focus: str
    best_score: int | None = None  # Your best score so far (None = never tried)


class ReadAloudIn(BaseModel):
    transcript: str = Field(min_length=1, max_length=500)  # What the browser heard you say


class WordResult(BaseModel):
    word: str
    status: str  # "correct", "wrong" or "missed"
    heard: str | None = None


class ReadAloudResult(BaseModel):
    score: int
    words: list[WordResult]
    best_score: int


class ScenarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    description: str
    level: str
    ai_role: str
    user_role: str
    goal: str


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str  # "user" or "assistant"
    content: str


class StartConversationIn(BaseModel):
    scenario_slug: str


class MessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=500)


class Correction(BaseModel):
    original: str     # What the learner said
    better: str       # A more correct or natural way to say it
    explanation: str  # Why, in simple English


class ConversationFeedback(BaseModel):
    """What the AI must return when a conversation finishes (structured output)."""
    summary: str                 # 2–3 encouraging sentences about how it went
    goal_achieved: bool          # Did the learner do what the scenario asked?
    strengths: list[str]         # Things the learner did well
    corrections: list[Correction]
    useful_phrases: list[str]    # Natural phrases they could use next time
    grammar_score: int           # 1–5
    vocabulary_score: int        # 1–5
    fluency_score: int           # 1–5


class ConversationOut(BaseModel):
    id: int
    scenario: ScenarioOut
    messages: list[ChatMessageOut]
    finished: bool
    turns_left: int  # How many more messages the learner can send
    feedback: ConversationFeedback | None = None


# ---------- AI Tutor agent ----------

class TutorMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str              # "user" or "assistant"
    content: str           # Markdown text
    tools_used: list[str]  # Which tools the tutor used for this answer


class TutorConversationOut(BaseModel):
    id: int | None        # None = no conversation yet
    messages: list[TutorMessageOut]
    messages_left: int


# ---------- Progress: XP, streaks, badges (Phase 5) ----------

class BadgeOut(BaseModel):
    key: str
    name: str
    emoji: str
    description: str
    earned_at: datetime | None  # None = not earned yet


class ProgressSummary(BaseModel):
    total_xp: int
    today_xp: int
    week_xp: int
    daily_goal_xp: int
    streak: int
    badges: list[BadgeOut]
    new_badges: list[BadgeOut]  # Earned just now; the dashboard celebrates these


class LeaderboardRow(BaseModel):
    rank: int
    display_name: str
    xp: int
    is_me: bool


class Leaderboard(BaseModel):
    week_start: date
    rows: list[LeaderboardRow]
    my_rank: int | None  # None = you haven't earned XP this week (or you're hidden)


class QuizResultIn(BaseModel):
    correct: int = Field(ge=0, le=30)
    total: int = Field(ge=1, le=30)


class XpAwarded(BaseModel):
    xp: int


# ---------- Listening and reading (Phase 6) ----------

class TextSummary(BaseModel):
    slug: str
    kind: str
    title: str
    level: str
    question_count: int
    best_correct: int | None  # Your best result so far (None = not tried)


class TextQuestionOut(BaseModel):
    question: str
    options: list[str]  # No answer here!


class DictionaryWord(BaseModel):
    """A word in the text that's in our vocabulary list, so the reader can tap it."""
    id: int
    word: str
    meaning: str
    in_deck: bool


class TextDetail(BaseModel):
    slug: str
    kind: str
    title: str
    level: str
    body: str  # For listening, the browser reads this aloud and shows it only after answering
    questions: list[TextQuestionOut]
    dictionary_words: list[DictionaryWord]


class TextAnswersIn(BaseModel):
    answers: list[int]  # The chosen option index for each question, in order


class TextResult(BaseModel):
    correct: int
    total: int
    results: list[bool]          # Right or wrong, per question
    correct_answers: list[int]   # The right option per question
    xp: int


class DictationIn(BaseModel):
    typed: str = Field(min_length=1, max_length=500)


class DictationResult(BaseModel):
    score: int
    words: list[WordResult]
    sentence: str  # Revealed after answering
    xp: int


# ---------- Writing (Phase 6) ----------

class WritingPromptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    level: str
    prompt: str
    min_words: int
    max_words: int


class WritingIn(BaseModel):
    text: str = Field(min_length=10, max_length=3000)


class WritingFeedback(BaseModel):
    """What the AI must return for a piece of writing (structured output)."""
    cefr_estimate: str           # e.g. "A2" or "B1"
    score: int                   # 1–10 overall
    summary: str                 # 2–3 encouraging sentences
    task_achieved: bool          # Did they answer the prompt?
    strengths: list[str]
    corrections: list[Correction]
    improved_version: str        # Their text, corrected and a little more natural
    vocabulary_tips: list[str]   # Better words or phrases they could use


class WritingSubmissionOut(BaseModel):
    id: int
    prompt_slug: str
    prompt_title: str
    text: str
    feedback: WritingFeedback
    created_at: datetime
    xp: int = 0


# ---------- Placement test ----------

class PlacementQuestionOut(BaseModel):
    question: str
    options: list[str]


class PlacementIn(BaseModel):
    answers: list[int]


class PlacementResult(BaseModel):
    level: str
    correct: int
    total: int


# ---------- Learning path, lessons and mistakes ----------

class PathLessonOut(BaseModel):
    slug: str
    title: str
    status: str  # "done", "current" (the next one to do), "open" (unlocked) or "locked"
    best_accuracy: int | None


class PathUnitOut(BaseModel):
    slug: str
    title: str
    description: str
    level: str
    lessons: list[PathLessonOut]


class PathOut(BaseModel):
    units: list[PathUnitOut]
    next_lesson: str | None  # Slug of the lesson to do next (None = path finished)
    lessons_done: int
    lessons_total: int
    mistakes_count: int


class ExerciseView(BaseModel):
    """One exercise as the browser sees it. Which fields are filled depends on `kind`."""
    source: str = "path"  # "path" or "grammar" (mistakes practice mixes both)
    id: int
    kind: str
    prompt: str = ""
    options: list[str] = []
    tiles: list[str] = []
    left: list[str] = []
    right: list[str] = []
    audio: str = ""
    text: str = ""


class LessonOut(BaseModel):
    slug: str
    title: str
    unit_title: str
    level: str
    exercises: list[ExerciseView]


class PathAnswerIn(BaseModel):
    # A string for most kinds; for "match", a list of [left, right] pairs.
    answer: str | list[list[str]]

    @field_validator("answer")
    @classmethod
    def not_too_big(cls, value):
        # A validator = our own extra check. Stops someone sending a giant answer.
        if isinstance(value, str) and len(value) > 500:
            raise ValueError("Answer is too long")
        if isinstance(value, list) and len(value) > 20:
            raise ValueError("Too many pairs")
        return value


class CheckOut(BaseModel):
    correct: bool
    correct_answer: str
    explanation: str = ""
    score: int | None = None
    words: list[WordResult] = []


class LessonCompleteIn(BaseModel):
    correct: int = Field(ge=0, le=100)  # Right on the FIRST try
    total: int = Field(ge=1, le=100)


class LessonCompleteOut(BaseModel):
    xp: int
    accuracy: int
    first_time: bool
    next_lesson: str | None


class MistakesDoneIn(BaseModel):
    fixed: int = Field(ge=0, le=100)
