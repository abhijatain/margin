"""Shared test fixtures.

API tests are black-box: they build the real app and call it over HTTP, the
same way the web app does. They never call internal functions directly.
"""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    # Built explicitly (not from the environment), so a developer's own
    # APP_ENV or LOG_LEVEL can't change test results.
    return Settings(app_env="test", log_level="WARNING", log_json=False, git_sha="test-sha")


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    # raise_server_exceptions=False: let unexpected errors become 500 responses,
    # exactly as a real client would see them.
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
