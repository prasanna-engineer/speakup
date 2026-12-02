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
│   ├── app/
│   │   ├── main.py         Starts the server, plugs in the routers
│   │   ├── config.py       Reads settings from .env
│   │   ├── database.py     Connects to PostgreSQL
│   │   ├── models.py       Database tables as Python classes
│   │   ├── schemas.py      Shape of JSON in and out
│   │   ├── security.py     Password hashing + login tokens
│   │   ├── deps.py         "Who is logged in?" helper
│   │   ├── srs.py          Spaced-repetition maths
│   │   ├── seed.py         Loads starter words
│   │   ├── seed_data/words.json
│   │   └── routers/
│   │       ├── auth.py        /register, /login, /me
│   │       └── vocabulary.py  topics, words, review, quiz, stats
│   └── tests/              Automatic checks (pytest)
└── frontend/               ← React
    ├── index.html          The one HTML page
    ├── vite.config.ts      Dev server + proxy to the backend
    └── src/
        ├── main.tsx        Starts React, sets up providers
        ├── App.tsx         Top menu + which page for which URL
        ├── api.ts          All calls to the backend
        ├── auth.tsx        Remembers who is logged in
        ├── components/     Reusable pieces (Button, Card, SpeakButton)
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

If something breaks: read the error message top to bottom. Check the backend terminal for Python errors and the browser console (Right-click → Inspect → Console) for React errors.
