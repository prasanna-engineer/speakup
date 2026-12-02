"""
main.py — The starting point of the backend.

Run it with:   uvicorn app.main:app --reload
Then open:     http://localhost:8000/docs   (interactive API playground)
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  — importing registers the tables with Base
from app.config import settings
from app.database import Base, engine
from app.routers import auth, grammar, speaking, tutor, vocabulary


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Code before `yield` runs once when the server starts.
    # create_all makes any tables that don't exist yet. (Later we'll switch to
    # Alembic "migrations", which can also change existing tables safely.)
    Base.metadata.create_all(bind=engine)
    yield
    # Code after `yield` would run when the server stops.


app = FastAPI(title="SpeakUp API", version="0.1.0", lifespan=lifespan)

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


@app.get("/api/health")
def health():
    """A tiny endpoint AWS (and you) can call to check the server is alive."""
    return {"status": "ok"}
