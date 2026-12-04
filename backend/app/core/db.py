"""Database access: the SQLAlchemy engine, sessions, and the base class for tables.

How a request uses the database:

1. ``create_app`` builds one engine (a pool of connections) per app.
   Building it doesn't connect; the first query does.
2. An endpoint asks for a session with ``session: AsyncSession = Depends(get_session)``.
3. ``get_session`` opens a transaction for the whole request. If the endpoint
   finishes normally, everything is **committed together**; if anything raises,
   everything is **rolled back**. Business code never calls ``commit()`` itself.

We use psycopg 3, which supports both async (the API) and sync (Alembic
migrations) with the same ``postgresql+psycopg://`` URL.
"""

import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Annotated

import structlog
from fastapi import Depends, Request
from sqlalchemy import DateTime, MetaData, func, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.core.config import Settings

logger = structlog.get_logger("app.db")

# Predictable names for indexes and constraints, e.g. "fk_tasks_problem_id_problems".
# Without this, Postgres invents names, and Alembic can't reliably find them
# later to rename or drop them in a migration.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Parent class of every table. Each module defines its tables in its own ``models.py``."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class IdMixin:
    """A random UUID primary key.

    UUIDs (not 1, 2, 3…) so IDs can't be guessed or counted from outside, and
    can be created in code before the row is saved.
    """

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)


class CreatedAtMixin:
    """When the row was created, set by Postgres in UTC."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


def create_engine(settings: Settings) -> AsyncEngine:
    """Build the connection pool. Doesn't connect yet, so it's safe to call anywhere."""
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_size=settings.db_pool_size,
        # Check a pooled connection still works before using it, so a database
        # restart doesn't turn into errors for the next few requests.
        pool_pre_ping=True,
        echo=settings.db_echo,  # log every SQL statement; local debugging only
        connect_args={
            # Give up connecting after a few seconds instead of hanging the request.
            "connect_timeout": settings.db_connect_timeout_seconds,
            # Applied to every connection in the pool: cancel runaway queries.
            "options": f"-c statement_timeout={settings.db_statement_timeout_ms}",
        },
    )


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    # expire_on_commit=False: objects stay readable after commit, so a response
    # can be built from them without another query.
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session and one transaction per request.

    Commits when the endpoint returns; rolls back if it raises. That way a
    request either saves everything it changed or nothing.
    """
    sessionmaker: async_sessionmaker[AsyncSession] = request.app.state.sessionmaker
    async with sessionmaker() as session, session.begin():
        yield session


# Use this as an endpoint parameter type to get the request's session:
#     async def create_task(..., session: DbSession) -> TaskOut:
#
# scope="function" is essential: it makes FastAPI run the commit right after the
# endpoint returns and BEFORE the response is sent. With the default, the commit
# happens after the client has already received "200 OK", so a failed commit
# would tell the client its data was saved when it wasn't.
DbSession = Annotated[AsyncSession, Depends(get_session, scope="function")]


class PostgresCheck:
    """Health check: can we run a trivial query? Never raises; returns False instead."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def __call__(self) -> bool:
        try:
            async with self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except Exception as exc:  # any failure means "not healthy"
            # Log the kind of error (not the message, which can contain the URL).
            logger.warning("health_check_failed", check="postgres", error=type(exc).__name__)
            return False
        return True
