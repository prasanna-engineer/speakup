"""
main.py — The starting point of the backend.

Run it with:   uvicorn app.main:app --reload
Then open:     http://localhost:8000/docs   (interactive API playground)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, grammar, path, placement, practice, progress, speaking, tutor, vocabulary, writing

# The database tables are created and updated by Alembic migrations, not here.
# Before starting the server the first time (and after pulling new code), run:
#     alembic upgrade head
app = FastAPI(title="SpeakUp API", version="1.0.0")

# CORS: browsers block a website from calling a different address unless the
# server allows it. This allows our React app's address.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Plug in each feature's endpoints under /api/v1
app.include_router(auth.router, prefix="/api/v1")
app.include_router(vocabulary.router, prefix="/api/v1")
app.include_router(grammar.router, prefix="/api/v1")
app.include_router(speaking.router, prefix="/api/v1")
app.include_router(tutor.router, prefix="/api/v1")
app.include_router(progress.router, prefix="/api/v1")
app.include_router(practice.router, prefix="/api/v1")
app.include_router(writing.router, prefix="/api/v1")
app.include_router(placement.router, prefix="/api/v1")
app.include_router(path.router, prefix="/api/v1")


@app.get("/api/health")
def health():
    """A tiny endpoint AWS (and you) can call to check the server is alive."""
    return {"status": "ok"}
