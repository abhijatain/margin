"""Log output: JSON lines in staging/production, readable text locally."""

import json
import logging
from collections.abc import Iterator

import pytest
import structlog

from app.core.config import Settings
from app.core.logging import configure_logging


@pytest.fixture(autouse=True)
def _restore_logging() -> Iterator[None]:
    # configure_logging changes global state; put the test settings back after each test
    # so other tests keep their quiet output.
    yield
    configure_logging(Settings(app_env="test", log_level="WARNING", log_json=False))


def test_json_mode_writes_one_json_object_per_line(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(Settings(app_env="test", log_level="INFO", log_json=True))
    structlog.contextvars.bind_contextvars(request_id="abc123")

    structlog.get_logger("test").info("order_saved", order_id=42)
    structlog.contextvars.clear_contextvars()

    line = capsys.readouterr().out.strip().splitlines()[-1]
    record = json.loads(line)  # fails if the line isn't valid JSON
    assert record["event"] == "order_saved"
    assert record["order_id"] == 42
    assert record["request_id"] == "abc123"  # context values reach every line
    assert record["level"] == "info"
    assert "timestamp" in record


def test_lines_below_the_level_are_dropped(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(Settings(app_env="test", log_level="WARNING", log_json=True))

    structlog.get_logger("test").info("too_detailed")

    assert "too_detailed" not in capsys.readouterr().out


def test_uvicorn_access_log_is_switched_off() -> None:
    # Our middleware writes a better access line, with the request ID.
    configure_logging(Settings(app_env="test", log_json=False))

    assert logging.getLogger("uvicorn.access").disabled is True
