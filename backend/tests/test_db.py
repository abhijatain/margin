"""One transaction per request: a request saves everything it changed, or nothing."""

from collections.abc import Iterator

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.db import DbSession
from tests.helpers import TEST_DATABASE_URL


@pytest.fixture
def notes_table() -> Iterator[None]:
    """A throwaway table that exists only during these tests.

    Its unique rule is checked only at COMMIT (DEFERRABLE INITIALLY DEFERRED),
    so a test can make the very last step of saving fail.
    """
    engine = create_engine(TEST_DATABASE_URL)
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS test_notes (body text NOT NULL, "
                "CONSTRAINT test_notes_unique UNIQUE (body) DEFERRABLE INITIALLY DEFERRED)"
            )
        )
    yield
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE test_notes"))
    engine.dispose()


def _saved_notes() -> list[str]:
    engine = create_engine(TEST_DATABASE_URL)
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT body FROM test_notes ORDER BY body")).all()
    engine.dispose()
    return [row.body for row in rows]


def _add_note_routes(app: FastAPI) -> None:
    router = APIRouter()

    @router.post("/notes/{body}")
    async def add_note(body: str, session: DbSession) -> dict[str, str]:
        await session.execute(text("INSERT INTO test_notes (body) VALUES (:b)"), {"b": body})
        return {"saved": body}

    @router.post("/notes/{body}/then-fail")
    async def add_note_then_fail(body: str, session: DbSession) -> None:
        await session.execute(text("INSERT INTO test_notes (body) VALUES (:b)"), {"b": body})
        raise RuntimeError("something went wrong after saving")

    @router.post("/notes/{body}/twice")
    async def add_note_twice(body: str, session: DbSession) -> dict[str, str]:
        # Both inserts succeed here; the duplicate is only rejected at COMMIT.
        for _ in range(2):
            await session.execute(text("INSERT INTO test_notes (body) VALUES (:b)"), {"b": body})
        return {"saved": body}

    app.include_router(router, prefix="/api/test")


@pytest.mark.usefixtures("notes_table")
def test_changes_are_committed_when_the_request_succeeds(app: FastAPI, client: TestClient) -> None:
    _add_note_routes(app)

    response = client.post("/api/test/notes/hello")

    assert response.status_code == 200
    assert _saved_notes() == ["hello"]


@pytest.mark.usefixtures("notes_table")
def test_changes_are_rolled_back_when_the_request_fails(app: FastAPI, client: TestClient) -> None:
    _add_note_routes(app)

    response = client.post("/api/test/notes/half-done/then-fail")

    assert response.status_code == 500
    assert _saved_notes() == []  # nothing half-saved


@pytest.mark.usefixtures("notes_table")
def test_client_is_told_when_saving_fails_at_commit(app: FastAPI, client: TestClient) -> None:
    # The endpoint returns normally, but the database refuses the commit. The
    # client must get an error, never a "saved" response for data that wasn't saved.
    _add_note_routes(app)

    response = client.post("/api/test/notes/dup/twice")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert _saved_notes() == []


@pytest.mark.anyio
async def test_slow_queries_are_cancelled() -> None:
    from sqlalchemy.exc import DBAPIError

    from app.core.db import create_engine as create_app_engine
    from tests.helpers import make_settings

    engine = create_app_engine(make_settings(db_statement_timeout_ms=100))
    try:
        async with engine.connect() as connection:
            with pytest.raises(DBAPIError, match="statement timeout"):
                await connection.execute(text("SELECT pg_sleep(2)"))
    finally:
        await engine.dispose()
