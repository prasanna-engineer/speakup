"""
migrations/env.py — Tells Alembic how to reach our database and what our tables look like.

WHAT ARE MIGRATIONS?
  `Base.metadata.create_all()` can create NEW tables, but it can't change an
  existing one (for example, add a column). Alembic can. Each change to
  models.py gets a small "migration" script in migrations/versions/ that says
  how to upgrade the database. They run in order, like a history of the schema.

Everyday commands (run from the backend folder):
  alembic revision --autogenerate -m "add xyz"   # write a migration from your model changes
  alembic upgrade head                             # apply all migrations
  alembic current                                  # which migration is the database on?
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app import models  # noqa: F401  — importing registers every table with Base
from app.config import settings
from app.database import Base

config = context.config
# Use the same DATABASE_URL as the app (from .env), not a value written in alembic.ini.
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Alembic compares this (our models) with the real database to write migrations.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Write the SQL to the screen instead of running it (alembic upgrade head --sql)."""
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect to the database and run the migrations."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
