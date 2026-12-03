# Backend container: Python 3.12 + our FastAPI app.
# Build:  docker build -t speakup-backend ./backend   (run from the project folder)

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install libraries first: Docker reuses this layer when only the code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Our code, migrations and starter content (see .dockerignore for what's left out).
COPY . .

# A non-administrator user runs the app, so a problem in the app can't change the system.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# Before starting, update the database tables (safe to run every time), then start the server.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
