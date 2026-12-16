import os
from collections.abc import Generator
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Base(DeclarativeBase):
    pass


class DatabaseConfigurationError(RuntimeError):
    pass


def create_database_engine() -> Engine:
    load_dotenv(PROJECT_ROOT / ".env")
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise DatabaseConfigurationError(
            "DATABASE_URL is not set. Copy .env.example to .env and configure "
            "the PostgreSQL connection."
        )

    engine: Engine | None = None
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except (SQLAlchemyError, ValueError) as exc:
        if engine is not None:
            engine.dispose()
        raise DatabaseConfigurationError(
            "Could not connect to PostgreSQL. Check DATABASE_URL, the "
            "database credentials, and server availability."
        ) from exc

    return engine


def get_db(request: Request) -> Generator[Session | None, None, None]:
    session_factory = getattr(request.app.state, "session_factory", None)
    if session_factory is None:
        yield None
        return

    session = session_factory()
    try:
        yield session
    finally:
        session.close()
