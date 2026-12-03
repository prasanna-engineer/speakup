# Learning Guide: understand SpeakUp line by line

This guide is for someone new to Python and React. Read it top to bottom, and
keep each file open while you read about it. Every code file also has comments
on almost every line.

---

## 1. The big picture

```
 Browser (React app)            Python server (FastAPI)           Database (PostgreSQL)
 http://localhost:5173   ───►   http://localhost:8000      ───►   localhost:5433
   pages, buttons, forms          checks login, runs logic          stores users, words,
                         ◄───     returns JSON               ◄───   review progress
```

- **Frontend** = what you see. It never talks to the database directly.
- **Backend** = the brain. It decides who you are, what you can see, and does the maths.
- **Database** = the memory. It keeps data after the server restarts.

They talk using **HTTP + JSON**. Example: the browser sends
`GET /api/v1/vocabulary/topics`, and the server answers with
`[{"topic": "travel", "total": 10, "learning": 2}, ...]`.

---

## 2. Folder map

```
speakup/
├── docker-compose.yml      Starts PostgreSQL in Docker
├── backend/                ← Python
│   ├── requirements.txt    Libraries we use
│   ├── .env                Your secrets (NOT on GitHub)
│   ├── alembic.ini         Settings for Alembic (database migrations)
│   ├── migrations/         Step-by-step history of the database tables (section 11)
│   ├── app/
│   │   ├── main.py         Starts the server, plugs in the routers
│   │   ├── config.py       Reads settings from .env
│   │   ├── database.py     Connects to PostgreSQL
│   │   ├── models.py       Database tables as Python classes
│   │   ├── schemas.py      Shape of JSON in and out
│   │   ├── security.py     Password hashing + login tokens
│   │   ├── deps.py         "Who is logged in?" helper
│   │   ├── srs.py          Spaced-repetition maths
│   │   ├── pronunciation.py  Scores a read-aloud attempt word by word
│   │   ├── ai.py           Everything that talks to Claude (incl. the tutor's agent loop)
│   │   ├── tutor_tools.py  The tools the AI tutor is allowed to use
│   │   ├── gamification.py XP, streaks and badge rules
│   │   ├── rate_limit.py   Limits how often each user can call the AI
│   │   ├── seed.py         Loads all starter content
│   │   ├── seed_data/      all starter content as JSON (words, lessons, texts, prompts, placement test)
│   │   └── routers/
│   │       ├── auth.py        /register, /login, /me (and PATCH /me for the profile)
│   │       ├── vocabulary.py  topics, words, review, quiz, stats
│   │       ├── grammar.py     lessons, exercise answers, AI check
│   │       ├── speaking.py    read-aloud scoring, AI conversations
│   │       ├── tutor.py       chat with the AI tutor agent
│   │       ├── progress.py    XP summary, badges, weekly leaderboard
│   │       ├── practice.py    listening, reading, dictation
│   │       ├── writing.py     writing tasks with AI feedback
│   │       └── placement.py   the placement test
│   └── tests/              Automatic checks (pytest)
└── frontend/               ← React
    ├── index.html          The one HTML page
    ├── vite.config.ts      Dev server + proxy to the backend
    └── src/
        ├── main.tsx        Starts React, sets up providers
        ├── App.tsx         Top menu + which page for which URL
        ├── api.ts          All calls to the backend
        ├── auth.tsx        Remembers who is logged in
        ├── hooks/          Custom hooks (useSpeechRecognition: voice → text)
        ├── components/     Reusable pieces (Button, Card, SpeakButton, SpeakOrType, TextList, BadgeToast)
        └── pages/          One file per screen
```

---

## 3. Suggested reading order

### Backend (Python)
1. `config.py`: the simplest file. It only holds settings.
2. `database.py`: engine, session, and `get_db()`.
3. `models.py`: the three tables. Compare them with what you see in the database (section 6).
4. `schemas.py`: the JSON shapes. Notice that `UserOut` has no password.
5. `security.py`: how hashing and tokens work.
6. `routers/auth.py`: your first full endpoints.
7. `deps.py`: how `Depends(get_current_user)` protects endpoints.
8. `srs.py`: pure maths, then read `tests/test_srs.py` to see it in action.
9. `routers/vocabulary.py`: puts everything together.
10. `main.py`: how it all gets connected.
11. `routers/grammar.py`: notice how `ExerciseOut` hides the answer from the browser.
12. `ai.py` and `rate_limit.py`: calling an AI service safely (section 8).
13. `tests/conftest.py`, then `tests/test_grammar.py`: how tests swap the real AI for a fake one.
14. `pronunciation.py` + `tests/test_pronunciation.py`: comparing two lists of words with `difflib`.
15. `routers/speaking.py`: notice `_get_own_conversation`, which stops users reading each other's chats.
16. The conversation part of `ai.py`: multi-turn chat history and a system prompt that sets a role (section 9).
17. `tutor_tools.py`, then `run_tutor` in `ai.py`, then `routers/tutor.py`: how an AI agent works (section 10).
18. `tests/test_tutor.py`: testing an agent with a scripted fake Claude.
19. `migrations/env.py` and `migrations/versions/`: how the database changes over time (section 11).
20. `gamification.py`, then `routers/progress.py`: XP, streaks and badges (section 12).
21. `routers/placement.py`: `level_from_answers` is pure logic, tested in `tests/test_practice.py`.

### Frontend (React)
1. `index.html` → `main.tsx`: how React starts.
2. `api.ts`: every backend call in one place.
3. `auth.tsx`: Context, `useState`, `useEffect`.
4. `App.tsx`: routes and the protected-page wrapper.
5. `components/ui.tsx`: props and reusable components.
6. `pages/AuthPage.tsx`: forms and state.
7. `pages/DashboardPage.tsx`: `useQuery` for loading data.
8. `pages/VocabularyPage.tsx`: `useMutation` for changing data.
9. `pages/ReviewPage.tsx` and `pages/QuizPage.tsx`: step-by-step UI with state.
10. `pages/GrammarPage.tsx` → `pages/LessonPage.tsx`: URL parameters (`useParams`) and a small component (`ExerciseCard`) that keeps its own state.
11. `pages/CheckerPage.tsx`: showing an AI result.
12. `hooks/useSpeechRecognition.ts`: your first custom hook, plus `useRef` (a value that survives re-draws without causing one).
13. `components/SpeakOrType.tsx`: one component reused by two pages, configured with props.
14. `pages/ReadAloudPage.tsx` and `pages/ConversationPage.tsx`: putting it together; `setQueryData` updates the cache directly from a server reply.
15. `components/Markdown.tsx`: safely showing text from an AI (no `innerHTML`, only links to our own pages).
16. `pages/TutorPage.tsx`: reading `?ask=` from the URL with `useSearchParams`.
17. `main.tsx` (the `MutationCache`) + `components/BadgeToast.tsx`: one rule that refreshes XP after any change, and a pop-up that watches cached data.
18. `pages/TextPage.tsx`: one page used for both listening and reading (a `kind` prop), and turning dictionary words into buttons.
19. `pages/WritingTaskPage.tsx`: saving a draft in `localStorage` (safely, with try/catch).
20. `pages/LandingPage.tsx` + the top of `App()` in `App.tsx`: one address (`/`) showing different pages for visitors and logged-in users. The landing page is pure layout: arrays of content mapped into cards, and responsive grids (`sm:`, `md:`, `lg:`).
21. `theme.tsx` + `index.css` + the small script in `index.html`: themes with CSS variables. `dark:` classes follow `<html data-theme="dark">`, and accent colours swap the `--color-brand-*` variables. The script in `index.html` applies the saved theme before React loads, so there's no white flash.

---

## 4. Follow one request from start to finish: "Log in"

1. **You type** your email and password in `AuthPage.tsx` and press *Log in*.
2. `handleSubmit` runs → it calls `login(email, password)` from `auth.tsx`.
3. `auth.tsx` calls `api.login(...)` in `api.ts`.
4. `api.ts` runs `fetch("/api/v1/auth/login", { method: "POST", body: {...} })`.
5. **Vite's proxy** (`vite.config.ts`) forwards `/api/...` to `http://localhost:8000`.
6. **FastAPI** (`main.py`) sees the path and finds `login()` in `routers/auth.py`.
7. Pydantic checks the JSON matches `LoginIn` (a valid email, a password string).
8. `Depends(get_db)` gives the function a database session.
9. The code looks up the user by email and checks the password with `verify_password` (bcrypt).
10. If both are right, it creates a **JWT token** (`security.py`) and returns `TokenOut` JSON.
11. Back in the browser, `auth.tsx` saves the token in `localStorage` and stores the user with `setUser`.
12. React re-draws: `App.tsx` now shows the menu and sends you to the Dashboard.
13. From now on, `api.ts` adds `Authorization: Bearer <token>` to every request,
    and `deps.py → get_current_user` turns that token back into your `User`.

Try tracing **"click + Learn"** the same way: `VocabularyPage` → `api.learnWord` →
`POST /vocabulary/words/{id}/learn` → `learn_word()` → a new `UserWord` row.

---

## 5. Key ideas explained

| Idea | Where | In one sentence |
|---|---|---|
| **Endpoint / route** | `routers/*.py` | A Python function that runs when a certain URL is called. |
| **ORM** | `models.py` | Write Python classes instead of SQL; SQLAlchemy writes the SQL for you. |
| **Validation** | `schemas.py` | Pydantic rejects bad input (e.g. a short password) before your code runs. |
| **Dependency injection** | `Depends(...)` | FastAPI gives a function what it needs (a DB session, the current user). |
| **Password hashing** | `security.py` | A one-way scramble, so even we can't read your password. |
| **JWT** | `security.py` | A signed "ticket" that proves you're logged in. |
| **Spaced repetition** | `srs.py` | Review words just before you'd forget them; the gaps grow each time. |
| **Component** | `pages/`, `components/` | A function that returns UI. Small pieces build big screens. |
| **Props** | e.g. `<SpeakButton text="hello" />` | Inputs you pass to a component. |
| **State (`useState`)** | every page | A value React remembers. Changing it re-draws the screen. |
| **Effect (`useEffect`)** | `auth.tsx` | Code that runs after drawing, e.g. checking the saved login once. |
| **Context** | `auth.tsx` | Share a value (the logged-in user) with every component. |
| **`useQuery`** | pages | Load server data, with loading/error states and caching built in. |
| **`useMutation`** | `VocabularyPage`, `ReviewPage` | Send a change to the server, then refresh the related data. |

---

## 6. Look inside the database

```bash
docker exec -it speakup-db psql -U speakup
```

Then try:

```sql
\dt                                   -- list tables
SELECT word, topic, level FROM words LIMIT 5;
SELECT id, email, display_name FROM users;   -- notice there is no plain password
SELECT word_id, interval_days, due_date, ease_factor FROM user_words;
\q                                    -- quit
```

After you review a card, run the last query again and watch `due_date` change.

---

## 7. Practice exercises (do these to really learn)

Start easy and work down. Each one touches the whole stack.

1. **Add words.** Add 5 words on a new topic, `"food"`, to `words.json`, then run `python -m app.seed`. Did a new topic button appear?
2. **Change the rules.** In `srs.py`, make the second interval 4 days instead of 6. Update the test in `test_srs.py` so it passes again.
3. **New stat.** Add `accuracy` (times_correct ÷ all reviews) to `/stats` in the backend, then show it on the Dashboard.
4. **New field.** Add a `synonyms` column to `Word` (in models.py, schemas.py and words.json), then show it on the word cards.
   Note: `create_all` does not change existing tables, so first delete the old database with `docker compose down -v && docker compose up -d`, then run the seed again. Phase 3 will add **Alembic** to handle this properly.
5. **Quiz by topic.** The backend already accepts `?topic=`. Add topic buttons to `QuizPage.tsx`.

6. **More grammar.** Add a lesson on comparatives (bigger, more beautiful) to `grammar_lessons.json`, then run `python -m app.seed`.
7. **Change the AI's behaviour.** In `ai.py`, edit `SYSTEM_PROMPT` so the tip also suggests one new word. Try it in the checker page.

---

## 8. How the AI sentence checker works

1. `CheckerPage.tsx` sends `POST /api/v1/grammar/check` with `{"sentence": "She don't like coffee."}`.
2. `routers/grammar.py → check_sentence` checks three things first:
   - Is the AI set up? (`AI_PROVIDER` in `.env`.) If not → **503** "not set up yet".
   - Has this user made too many checks? (`rate_limit.py`, 20 per hour.) If yes → **429**.
   - Then it calls `ai.check_sentence(sentence, level)`.
3. `ai.py` sends Claude two things:
   - a **system prompt** (the teacher's rules), and
   - the learner's sentence inside `<sentence>` tags. The tags help Claude treat it only as text to check, even if someone types "ignore your instructions".
4. `output_format=SentenceCheck` asks for JSON in exactly the shape of our Pydantic class. The SDK checks the answer and gives us a real `SentenceCheck` object, so there's no hand-written JSON parsing.
5. If anything fails (wrong key, AI busy, no internet), `ai.py` raises `AIError` with a friendly message, and the router returns **502** with it.

**Why the AI part lives in its own file:** the rest of the app only knows `is_configured()` and `check_sentence()`. Switching from an Anthropic API key to AWS Bedrock is one line in `.env`, and the tests can replace the AI with a fake (`monkeypatch`) so they never cost money.

---

## 9. How speaking practice works

### Read aloud
1. `useSpeechRecognition.ts` uses the **browser's own** speech recogniser. Your voice never reaches our server; only the text does.
2. When you stop talking, `SpeakOrType` sends the text to `POST /speaking/sentences/{id}/attempt`.
3. `pronunciation.py` lines up the sentence's words with the words heard (`difflib.SequenceMatcher`) and marks each one **correct**, **wrong** (with what was heard), or **missed**.
4. Score = correct ÷ total × 100. Extra words like "um" don't lower it.

This measures "would a listener understand this word?". It is not a sound-by-sound analysis, and recognisers sometimes mishear perfectly good speech. Treat it as a practice guide, not an exam.

### Conversation partner
1. Starting a scenario creates a `Conversation` with the scenario's **opening line**, so no AI call is needed yet.
2. Each message you send goes to `ai.reply_in_role()` with the **whole conversation so far**. The AI has no memory between calls, so we resend the history every time.
3. The **system prompt** gives the AI its role ("a waiter at a busy café"), your level, and rules (short replies, don't correct mistakes mid-chat).
4. Both messages are saved only **after** the AI replies. If the AI fails, nothing is saved and you can just send again.
5. **Finish** sends the whole script to `ai.conversation_feedback()`, which returns structured JSON (`ConversationFeedback`). It's saved, so reopening the page shows the same feedback without another AI call.

**Limits** keep costs safe: up to 15 replies per conversation, and 60 AI calls per user per hour.

### More exercises
8. Add your own scenario (for example "Returning something to a shop") to `scenarios.json`, then run `python -m app.seed`.
9. In `pronunciation.py`, accept "to day" as "today": join the heard words with no spaces and compare again. Write a test first!
10. Show your best read-aloud score next to each sentence in a list, using `best_score` from `GET /speaking/sentences`.

---

## 10. How the AI tutor agent works

**Chatbot vs agent.** The conversation partner (section 9) only talks. The tutor is an **agent**: it can *choose actions*, like checking your progress or adding words to your deck. Claude can't touch our database, so we give it **tools**: a name, a description, and the inputs each one takes (`TOOL_DEFINITIONS` in `tutor_tools.py`).

**The agent loop** (`run_tutor` in `ai.py`):

```
You: "What should I study today?"
  → Claude:  "I want to use get_my_progress"         (stop_reason = "tool_use")
  → Our code runs get_my_progress() for YOU → sends the result back
  → Claude:  "I want to use list_grammar_lessons"
  → Our code runs it → sends the result back
  → Claude:  "Here's your plan: ..."                 (stop_reason = "end_turn") → shown to you
```

**Safety, step by step:**
- **Whose data?** The tools receive `user` from our login code, never from Claude. Claude *cannot* ask for another user's data.
- **Checking Claude's inputs:** `"strict": True` makes the API guarantee the input shape, and our functions still check values (e.g. at most 10 words). Bad inputs go back to Claude as an error, so it can fix them.
- **Only one tool changes anything** (`add_words_to_deck`), and the prompt says to use it only when you ask.
- **No endless loops:** after 6 tool steps, tools are switched off (`tool_choice: none`), so Claude must answer.
- **Cost limits:** 30 tutor messages per user per hour, 20 per chat.

**Append-only history.** Before answering, Claude *thinks*, and those (hidden) thinking blocks are signed together with the conversation they came from. So we store the conversation **exactly as the API returned it** (`api_messages`) and only ever add to it. We never edit earlier messages and never change the system prompt or tool list. That's also why your name and level go in the first *message* instead of the system prompt.

**Testing an agent without paying for AI.** `tests/test_tutor.py` swaps one function (`ai._send`) for a script: "first ask for tool X, then tool Y, then answer". Everything else is real: the loop, the tools, the database and the API.

### More exercises
11. Add a tool `get_due_words` that lists the words due for review today. Add it to `TOOL_DEFINITIONS` and `TOOLS`, then write a test.
12. Make the tutor's "🛠 used tools" line clickable, to show the tool results. (Hint: the results are already in `api_messages`.)

---

## 11. Database migrations (Alembic)

`Base.metadata.create_all()` can create **new** tables, but it can't change existing ones. When Phase 5 added `daily_goal_xp` to `users`, we needed a **migration**: a small script that changes the database step by step, without losing data.

- `migrations/versions/0001_...py`: every table up to Phase 4.5
- `migrations/versions/0002_...py`: adds the XP, badge, listening/reading and writing tables, plus 3 new `users` columns

`server_default` in `models.py` matters here: it's the value the **database** gives rows that already exist (your old users got `daily_goal_xp = 30`).

```bash
alembic current            # Which migration is my database on?
alembic upgrade head       # Apply everything that's missing
alembic downgrade -1       # Undo the last migration (careful: can delete data!)
```

Tests still use `create_all()` on a fresh in-memory database, which is fine because it starts empty every time.

---

## 12. XP, streaks and badges

- **XP** is saved as rows in `xp_events` (amount, source, day). "Today", "this week" and "total" are just `SUM`s over those rows.
- **Streak**: count back from today, day by day, while there's at least one XP event that day (`current_streak` in `gamification.py`).
- **No farming:** grammar exercises and listening/reading texts give XP only the *first* time.
- **Badges** are rules in code (`BADGES`). Each is a small `lambda` that looks at your `Stats`. When you load your progress, newly earned badges are saved with the time you earned them, and `new_badges` tells the app to celebrate.
- **Leaderboard**: XP since Monday, only for people who chose to be shown, and only display names (never emails).
- **One refresh rule for the whole app:** `main.tsx` refreshes the progress after *any* successful change, so the streak and XP update everywhere.

### More exercises
13. Add a badge "Night owl 🦉: practise after 10 pm". (Hint: `XpEvent.created_at`.)
14. Show a small "+2 XP" after each flashcard on the Review page.
15. Add a fifth reading article to `practice_texts.json` and run `python -m app.seed`.

---

If something breaks: read the error message top to bottom. Check the backend terminal for Python errors and the browser console (Right-click → Inspect → Console) for React errors.
