"""Small helpers shared by tests."""

import os
from pathlib import Path
from typing import Any

from alembic.config import Config
from pydantic import SecretStr

from app.core.config import Settings

BACKEND_DIR = Path(__file__).resolve().parents[1]

# The test database. CI sets TEST_DATABASE_URL to its Postgres service;
# locally it defaults to the margin_test database from backend/README.md.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://margin:margin@localhost:5432/margin_test"
)


def make_settings(**overrides: Any) -> Settings:
    """Settings for tests, built explicitly so a developer's own environment
    variables (APP_ENV, LOG_LEVEL, DATABASE_URL…) can't change test results."""
    values: dict[str, Any] = {
        "app_env": "test",
        "log_level": "WARNING",
        "log_json": False,
        "git_sha": "test-sha",
        "database_url": SecretStr(TEST_DATABASE_URL),
    }
    values.update(overrides)
    return Settings(**values)


def alembic_config(database_url: str = TEST_DATABASE_URL) -> Config:
    """Alembic config pointing at the test database, for running migrations in tests."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.attributes["database_url"] = database_url
    config.attributes["skip_logging"] = True
    return config
