"""Structured logging with structlog.

Every log line is a set of key-value pairs. Values bound with
``structlog.contextvars.bind_contextvars`` (such as ``request_id``) are added
to every line logged while handling that request, including lines from
deeper code that knows nothing about requests.

Rule: never log secrets or personal data (phone numbers, names, amounts tied
to a person). Log IDs instead.
"""

import logging
import sys

import structlog

from app.core.config import Settings


def configure_logging(settings: Settings) -> None:
    """Set up structlog and route the standard library's logging through it."""
    level = logging.getLevelNamesMapping()[settings.log_level]

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,  # adds request_id etc.
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
    ]

    renderer: structlog.types.Processor
    if settings.log_json:
        # One JSON object per line: easy to search in production.
        renderer = structlog.processors.JSONRenderer()
        shared_processors.append(structlog.processors.format_exc_info)
    else:
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=False,
    )

    # Libraries (uvicorn, sqlalchemy later) use the standard logging module.
    # Send them to stdout at the same level so all output ends up in one place.
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=level, force=True)
    # Our middleware writes one access line per request, so uvicorn's own
    # access log would duplicate it.
    logging.getLogger("uvicorn.access").disabled = True
