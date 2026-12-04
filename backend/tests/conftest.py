"""Shared test fixtures.

API tests are black-box: they build the real app and call it over HTTP, the
same way the web app does. They run against a real Postgres (the test
database), migrated once at the start of the test run.
"""

from collections.abc import AsyncIterator, Iterator

import pytest
from alembic import command
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app import models as _all_models  # noqa: F401  # registers every table on Base.metadata
from app.core.config import Settings
from app.core.db import Base
from app.main import create_app
from tests.helpers import TEST_DATABASE_URL, alembic_config, make_settings


@pytest.fixture(scope="session", autouse=True)
def _migrated_database() -> None:
    """Bring the test database up to the latest migration, once per test run."""
    try:
        engine = create_engine(TEST_DATABASE_URL, connect_args={"connect_timeout": 3})
        with engine.connect():
            pass
        engine.dispose()
    except OperationalError as exc:
        # Show the real reason (refused, wrong password, no such database…),
        # without the URL, which contains the password.
        reason = str(exc.orig).strip().splitlines()[0] if exc.orig else type(exc).__name__
        pytest.exit(
            f"Can't connect to the test database: {reason}\n"
            "Start Postgres and create margin_test (see backend/README.md), "
            "or set TEST_DATABASE_URL.",
            returncode=2,
        )
    command.upgrade(alembic_config(), "head")


@pytest.fixture(autouse=True)
def _empty_tables() -> Iterator[None]:
    """Every test starts with empty tables: whatever a test saved is deleted after it."""
    yield
    tables = [table.name for table in Base.metadata.sorted_tables]
    if not tables:
        return
    engine = create_engine(TEST_DATABASE_URL)
    with engine.begin() as connection:
        # TRUNCATE is much faster than DELETE; CASCADE follows foreign keys.
        connection.execute(text(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE"))
    engine.dispose()


@pytest.fixture
def anyio_backend() -> str:
    """Run `@pytest.mark.anyio` async tests on asyncio, like the app itself."""
    return "asyncio"


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """A database session for tests that call core functions directly.

    Changes are committed only if the test commits; `_empty_tables` cleans up after.
    """
    engine = create_async_engine(TEST_DATABASE_URL)
    async with AsyncSession(engine, expire_on_commit=False) as db_session:
        yield db_session
    await engine.dispose()


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    # raise_server_exceptions=False: let unexpected errors become 500 responses,
    # exactly as a real client would see them.
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
