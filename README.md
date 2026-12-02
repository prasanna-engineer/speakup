# SpeakUp — English Learning App

Practise English vocabulary with flashcards, spaced repetition and quizzes.
Grammar, speaking and AI conversation practice are coming in later phases.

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
python -m app.seed                # one time only: load the starter words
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

### Run the tests

```bash
cd backend && source .venv/bin/activate && pytest
```

---

## Roadmap

- [x] **Phase 1:** project setup, database, sign-up and login (JWT)
- [x] **Phase 2:** vocabulary by topic, spaced-repetition flashcards, quiz, pronunciation (browser voice)
- [ ] **Phase 3:** grammar lessons and an AI "check my sentence" tool (Claude via AWS Bedrock)
- [ ] **Phase 4:** speaking practice (read aloud, AI conversation partner)
- [ ] **Phase 5:** streaks, XP, badges
- [ ] **Phase 6:** listening, reading, writing
- [ ] **Phase 7:** deploy to AWS (S3 + CloudFront, App Runner/ECS, RDS) with GitHub Actions
