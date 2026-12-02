# SpeakUp — English Learning App

Practise English vocabulary with flashcards, spaced repetition and quizzes, learn grammar with
lessons and exercises, get AI feedback on your own sentences, read aloud with your microphone,
role-play real conversations with an AI partner, and ask an AI tutor agent what to study next.

**Stack:** React + TypeScript (frontend) · Python FastAPI (backend) · PostgreSQL (database) · AWS (deployment, later)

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
python -m app.seed                # load starter content: words, grammar, speaking (safe to re-run)
uvicorn app.main:app --reload     # start the server on http://localhost:8000
```

To try every endpoint in your browser, open http://localhost:8000/docs.

### 3. Start the frontend (Terminal 2)

```bash
cd frontend
npm install      # one time only
npm run dev      # start on http://localhost:5173
```

Open http://localhost:5173, create an account, and start learning.

### Turn on the AI features (optional)

The AI powers the sentence checker, the conversation partner and the tutor. Everything else
(including read-aloud) works without it. To turn it on, choose ONE option and edit `backend/.env`:

**Option A: Anthropic API key (easiest).** Create a key at https://console.anthropic.com, then set:

```
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

**Option B: AWS Bedrock (good for when we deploy to AWS).** In the AWS console, open Bedrock and enable
access to Claude models. Run `aws configure` on your computer, then set:

```
AI_PROVIDER=bedrock
AWS_REGION=us-east-1
```

Restart the backend after changing `.env`. To keep costs under control, each user can check
20 sentences, make 60 conversation calls and send 30 tutor messages per hour. Each conversation
has up to 15 replies, and each tutor chat up to 20 messages.

**Microphone:** speaking uses the browser's built-in speech recognition, which works in Chrome,
Edge and Safari. In other browsers, learners can type instead.

### Run the tests

```bash
cd backend && source .venv/bin/activate && pytest
```

---

## Roadmap

- [x] **Phase 1:** project setup, database, sign-up and login (JWT)
- [x] **Phase 2:** vocabulary by topic, spaced-repetition flashcards, quiz, pronunciation (browser voice)
- [x] **Phase 3:** grammar lessons with exercises, and an AI "check my sentence" tool (Claude)
- [x] **Phase 4:** speaking practice (read aloud with scoring, AI conversation partner with feedback)
- [x] **Phase 4.5:** AI tutor agent that checks your progress and sets up practice (Claude with tools)
- [ ] **Phase 5:** streaks, XP, badges
- [ ] **Phase 6:** listening, reading, writing
- [ ] **Phase 7:** deploy to AWS (S3 + CloudFront, App Runner/ECS, RDS) with GitHub Actions
