"""
database.py — How we connect to PostgreSQL.

Three ideas:
  engine   = the connection to the database (created once)
  Session  = a "conversation" with the database: we read, change, then commit
  Base     = the parent class for every table we define in models.py
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

# create_engine knows how to talk to the database at this URL.
# pool_pre_ping=True checks a connection is still alive before using it.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# A factory: every time we call SessionLocal() we get a new session.
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Every table class in models.py inherits from this."""
    pass


def get_db():
    """
    FastAPI "dependency" that gives each request its own database session.

    `yield` hands the session to the endpoint. When the endpoint finishes
    (even with an error), the code after yield runs and closes the session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
