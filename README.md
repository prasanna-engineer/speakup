# SpeakUp — English Learning App

An English practice app that covers all four skills, plus vocabulary and grammar:

- **Vocabulary:** words by topic, spaced-repetition flashcards, quizzes, pronunciation
- **Grammar:** lessons with exercises, and an AI "check my sentence" tool
- **Speaking:** read aloud with word-by-word scoring, and role-play conversations with an AI partner
- **Listening:** dictation and listening comprehension
- **Reading:** graded articles with tap-to-translate words
- **Writing:** writing tasks with detailed AI feedback
- **AI tutor:** an agent that checks your progress and sets up practice for you
- **Motivation:** XP, daily goals, streaks, badges and a weekly leaderboard
- **Placement test:** finds your starting level when you sign up

**Stack:** React + TypeScript (frontend) · Python FastAPI (backend) · PostgreSQL + Alembic (database) · Claude (AI) · AWS (deployment, next)

New to Python or React? Read **[LEARNING.md](LEARNING.md)**. It explains every part of the code in order.

---

## Run it on your computer

You need: **Docker Desktop**, **Python 3.12**, **Node.js 20+**.

### 1. Start the database (Terminal 1)

```bash
docker compose up -d
```

### 2. Start the backend (Terminal 1)

```bash
cd backend
python3.12 -m venv .venv          # one time only: create a private Python environment
source .venv/bin/activate         # every new terminal: switch to it
pip install -r requirements.txt   # one time only (and when requirements change)
cp .env.example .env              # one time only: then edit JWT_SECRET in .env
alembic upgrade head              # create/update the database tables (run after every pull)
python -m app.seed                # load starter content (safe to re-run)
uvicorn app.main:app --reload     # start the server on http://localhost:8000
```

To try every endpoint in your browser, open http://localhost:8000/docs.

### 3. Start the frontend (Terminal 2)

```bash
cd frontend
npm install      # one time only
npm run dev      # start on http://localhost:5173
```

Open http://localhost:5173, create an account, take the placement test (or skip it), and start learning.

### Turn on the AI features (optional)

The AI powers the sentence checker, the conversation partner, writing feedback and the tutor.
Everything else (vocabulary, grammar exercises, read-aloud, listening, reading, XP) works
without it. To turn it on, choose ONE option and edit `backend/.env`:

**Option A: Anthropic API key (easiest).** Create a key at https://console.anthropic.com, then set:

```
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

**Option C: Google Gemini (free tier).** Get a key at https://aistudio.google.com/apikey, then set:

```
AI_PROVIDER=gemini
GEMINI_API_KEY=your-key-here
```

**Option B: AWS Bedrock (good for when we deploy to AWS).** In the AWS console, open Bedrock and enable
access to Claude models. Run `aws configure` on your computer, then set:

```
AI_PROVIDER=bedrock
AWS_REGION=us-east-1
```

Restart the backend after changing `.env`. To keep costs under control, each user gets per hour:
20 sentence checks, 60 conversation calls, 30 tutor messages and 10 writing reviews.

**Microphone:** speaking uses the browser's built-in speech recognition, which works in Chrome,
Edge and Safari. In other browsers, learners can type instead.

### Changing the database tables

After editing `backend/app/models.py`:

```bash
cd backend
alembic revision --autogenerate -m "describe your change"   # writes a migration file
alembic upgrade head                                         # applies it
```

Always read the generated file in `migrations/versions/` before applying it.

### Run the tests

```bash
cd backend && source .venv/bin/activate && pytest
```

---

## Roadmap

- [x] **Phase 1:** project setup, database, sign-up and login (JWT)
- [x] **Phase 2:** vocabulary by topic, spaced-repetition flashcards, quiz, pronunciation (browser voice)
- [x] **Phase 3:** grammar lessons with exercises, and an AI "check my sentence" tool
- [x] **Phase 4:** speaking practice (read aloud with scoring, AI conversation partner with feedback)
- [x] **Phase 4.5:** AI tutor agent that checks your progress and sets up practice (Claude with tools)
- [x] **Phase 5:** XP, daily goal, streaks, badges, weekly leaderboard, profile settings
- [x] **Phase 6:** listening (dictation + comprehension), reading, writing with AI feedback, placement test
- [ ] **Phase 7:** deploy to AWS with GitHub Actions
