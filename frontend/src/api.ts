// api.ts — Every call to our Python backend goes through here.
//
// The TypeScript "types" below describe the JSON the backend sends.
// They match the Pydantic schemas in backend/app/schemas.py.

export type Level = "A1" | "A2" | "B1" | "B2" | "C1";
export type User = {
  id: number;
  email: string;
  display_name: string;
  level: Level;
  daily_goal_xp: number;
  placement_done: boolean;
  show_on_leaderboard: boolean;
};
export type ProfileUpdate = Partial<Pick<User, "display_name" | "level" | "daily_goal_xp" | "show_on_leaderboard">>;
export type TokenResponse = { access_token: string; token_type: string; user: User };

export type Word = {
  id: number;
  word: string;
  meaning: string;
  part_of_speech: string;
  ipa: string;
  example: string;
  topic: string;
  level: string;
};
export type WordWithStatus = Word & { is_learning: boolean }; // "&" = all fields of Word plus is_learning
export type Topic = { topic: string; total: number; learning: number };
export type ReviewCard = { word: Word; repetitions: number; interval_days: number; due_date: string };
export type ReviewResult = { word_id: number; next_due_date: string; interval_days: number; ease_factor: number };
export type Stats = { learning: number; due_today: number; mastered: number; total_words: number };
export type QuizQuestion = { word_id: number; word: string; options: string[]; answer_index: number };

const TOKEN_KEY = "speakup_token";

// The login token is saved in the browser's localStorage so you stay logged in after a refresh.
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

// A custom error type so pages can show the backend's message and check the status code.
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/**
 * Call the backend.
 *   request<Topic[]>("/vocabulary/topics")             → GET
 *   request("/auth/login", { method: "POST", body })   → POST with JSON
 * <T> is a "generic": it tells TypeScript what type the answer will be.
 */
async function request<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`; // Prove who we are

  const res = await fetch(`/api/v1${path}`, {
    method: options.method ?? "GET", // ?? = "use the right side if the left is null/undefined"
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });

  if (!res.ok) {
    // FastAPI errors look like {"detail": "message"} or {"detail": [ {msg: ...} ]}
    const data = await res.json().catch(() => ({}));
    const detail = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail;
    throw new ApiError(res.status, detail ?? `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

// One small function per endpoint. Pages call these instead of fetch().
export const api = {
  register: (email: string, password: string, display_name: string) =>
    request<TokenResponse>("/auth/register", { method: "POST", body: { email, password, display_name } }),
  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", { method: "POST", body: { email, password } }),
  me: () => request<User>("/auth/me"),
  updateMe: (changes: ProfileUpdate) => request<User>("/auth/me", { method: "PATCH", body: changes }),
  deleteMe: (password: string) => request<{ message: string }>("/auth/me", { method: "DELETE", body: { password } }),
  changePassword: (current_password: string, new_password: string) =>
    request<TokenResponse>("/auth/change-password", { method: "POST", body: { current_password, new_password } }),
  forgotPassword: (email: string) =>
    request<{ message: string }>("/auth/forgot-password", { method: "POST", body: { email } }),
  resetPassword: (token: string, new_password: string) =>
    request<{ message: string }>("/auth/reset-password", { method: "POST", body: { token, new_password } }),

  topics: () => request<Topic[]>("/vocabulary/topics"),
  words: (topic?: string) =>
    request<WordWithStatus[]>(`/vocabulary/words${topic ? `?topic=${encodeURIComponent(topic)}` : ""}`),
  learnWord: (id: number) => request<{ status: string }>(`/vocabulary/words/${id}/learn`, { method: "POST" }),
  dueCards: () => request<ReviewCard[]>("/vocabulary/review"),
  submitReview: (wordId: number, quality: number) =>
    request<ReviewResult>(`/vocabulary/review/${wordId}`, { method: "POST", body: { quality } }),
  stats: () => request<Stats>("/vocabulary/stats"),
  quiz: (topic?: string) =>
    request<QuizQuestion[]>(`/vocabulary/quiz${topic ? `?topic=${encodeURIComponent(topic)}` : ""}`),
  quizResult: (correct: number, total: number) =>
    request<{ xp: number }>("/vocabulary/quiz/result", { method: "POST", body: { correct, total } }),
};

// ---------- Grammar (Phase 3) ----------

export type LessonSummary = {
  slug: string;
  title: string;
  level: string;
  summary: string;
  total_exercises: number;
  solved_exercises: number;
};
export type Exercise = { id: number; kind: "choice" | "fill"; prompt: string; options: string[] };
export type LessonDetail = {
  slug: string;
  title: string;
  level: string;
  summary: string;
  explanation: string;
  examples: string[];
  common_mistakes: { wrong: string; right: string; why: string }[];
  exercises: Exercise[];
};
export type AnswerResult = { correct: boolean; correct_answer: string; explanation: string };
export type SentenceCheck = {
  is_correct: boolean;
  corrected_sentence: string;
  mistakes: { original: string; correction: string; explanation: string }[];
  tip: string;
};

export const grammarApi = {
  lessons: () => request<LessonSummary[]>("/grammar/lessons"),
  lesson: (slug: string) => request<LessonDetail>(`/grammar/lessons/${encodeURIComponent(slug)}`),
  answer: (exerciseId: number, answer: string) =>
    request<AnswerResult>(`/grammar/exercises/${exerciseId}/answer`, { method: "POST", body: { answer } }),
  check: (sentence: string) => request<SentenceCheck>("/grammar/check", { method: "POST", body: { sentence } }),
};

// ---------- Speaking (Phase 4) ----------

export type ReadAloudSentence = { id: number; text: string; level: string; focus: string; best_score: number | null };
export type WordResult = { word: string; status: "correct" | "wrong" | "missed"; heard: string | null };
export type ReadAloudResult = { score: number; words: WordResult[]; best_score: number };
export type Scenario = {
  slug: string;
  title: string;
  description: string;
  level: string;
  ai_role: string;
  user_role: string;
  goal: string;
};
export type ChatMessage = { role: "user" | "assistant"; content: string };
export type ConversationFeedback = {
  summary: string;
  goal_achieved: boolean;
  strengths: string[];
  corrections: { original: string; better: string; explanation: string }[];
  useful_phrases: string[];
  grammar_score: number;
  vocabulary_score: number;
  fluency_score: number;
};
export type Conversation = {
  id: number;
  scenario: Scenario;
  messages: ChatMessage[];
  finished: boolean;
  turns_left: number;
  feedback: ConversationFeedback | null;
};

export const speakingApi = {
  sentences: () => request<ReadAloudSentence[]>("/speaking/sentences"),
  attempt: (sentenceId: number, transcript: string) =>
    request<ReadAloudResult>(`/speaking/sentences/${sentenceId}/attempt`, { method: "POST", body: { transcript } }),
  scenarios: () => request<Scenario[]>("/speaking/scenarios"),
  start: (scenario_slug: string) =>
    request<Conversation>("/speaking/conversations", { method: "POST", body: { scenario_slug } }),
  conversation: (id: number) => request<Conversation>(`/speaking/conversations/${id}`),
  send: (id: number, content: string) =>
    request<Conversation>(`/speaking/conversations/${id}/messages`, { method: "POST", body: { content } }),
  finish: (id: number) => request<Conversation>(`/speaking/conversations/${id}/finish`, { method: "POST" }),
};

// ---------- AI Tutor agent ----------

export type TutorMessage = { role: "user" | "assistant"; content: string; tools_used: string[] };
export type TutorConversation = { id: number | null; messages: TutorMessage[]; messages_left: number };

export const tutorApi = {
  conversation: () => request<TutorConversation>("/tutor/conversation"),
  send: (content: string) => request<TutorConversation>("/tutor/messages", { method: "POST", body: { content } }),
  newChat: () => request<TutorConversation>("/tutor/new", { method: "POST" }),
};

// ---------- Progress: XP, streaks, badges (Phase 5) ----------

export type Badge = { key: string; name: string; emoji: string; description: string; earned_at: string | null };
export type ProgressSummary = {
  total_xp: number;
  today_xp: number;
  week_xp: number;
  daily_goal_xp: number;
  streak: number;
  badges: Badge[];
  new_badges: Badge[];
};
export type Leaderboard = {
  week_start: string;
  rows: { rank: number; display_name: string; xp: number; is_me: boolean }[];
  my_rank: number | null;
};

export const progressApi = {
  summary: () => request<ProgressSummary>("/progress/summary"),
  leaderboard: () => request<Leaderboard>("/progress/leaderboard"),
};

// ---------- Listening and reading (Phase 6) ----------

export type TextKind = "listening" | "reading";
export type TextSummary = { slug: string; kind: TextKind; title: string; level: string; question_count: number; best_correct: number | null };
export type DictionaryWord = { id: number; word: string; meaning: string; in_deck: boolean };
export type TextDetail = {
  slug: string;
  kind: TextKind;
  title: string;
  level: string;
  body: string;
  questions: { question: string; options: string[] }[];
  dictionary_words: DictionaryWord[];
};
export type TextResult = { correct: number; total: number; results: boolean[]; correct_answers: number[]; xp: number };
export type DictationResult = { score: number; words: WordResult[]; sentence: string; xp: number };

export const practiceApi = {
  texts: (kind: TextKind) => request<TextSummary[]>(`/practice/texts?kind=${kind}`),
  text: (slug: string) => request<TextDetail>(`/practice/texts/${encodeURIComponent(slug)}`),
  answer: (slug: string, answers: number[]) =>
    request<TextResult>(`/practice/texts/${encodeURIComponent(slug)}/answers`, { method: "POST", body: { answers } }),
  dictationIds: () => request<number[]>("/practice/dictation"),
  dictationAudio: (id: number) => request<{ id: number; level: string; text: string }>(`/practice/dictation/${id}/audio-text`),
  dictation: (id: number, typed: string) =>
    request<DictationResult>(`/practice/dictation/${id}`, { method: "POST", body: { typed } }),
};

// ---------- Writing (Phase 6) ----------

export type WritingPrompt = { slug: string; title: string; level: string; prompt: string; min_words: number; max_words: number };
export type WritingFeedback = {
  cefr_estimate: string;
  score: number;
  summary: string;
  task_achieved: boolean;
  strengths: string[];
  corrections: { original: string; better: string; explanation: string }[];
  improved_version: string;
  vocabulary_tips: string[];
};
export type WritingSubmission = {
  id: number;
  prompt_slug: string;
  prompt_title: string;
  text: string;
  feedback: WritingFeedback;
  created_at: string;
  xp: number;
};

export const writingApi = {
  prompts: () => request<WritingPrompt[]>("/writing/prompts"),
  prompt: (slug: string) => request<WritingPrompt>(`/writing/prompts/${encodeURIComponent(slug)}`),
  submit: (slug: string, text: string) =>
    request<WritingSubmission>(`/writing/prompts/${encodeURIComponent(slug)}/submit`, { method: "POST", body: { text } }),
  submissions: () => request<WritingSubmission[]>("/writing/submissions"),
};

// ---------- Placement test ----------

export const placementApi = {
  questions: () => request<{ question: string; options: string[] }[]>("/placement/questions"),
  submit: (answers: number[]) =>
    request<{ level: Level; correct: number; total: number }>("/placement/submit", { method: "POST", body: { answers } }),
  skip: () => request<User>("/placement/skip", { method: "POST" }),
};
