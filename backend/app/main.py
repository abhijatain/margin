"""Builds the FastAPI application.

Run locally with::

    uv run uvicorn app.main:create_app --factory --reload

``create_app`` is a factory (instead of a module-level ``app``) so each test
can build a fresh app with its own settings, and nothing runs at import time.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import Settings, get_settings
from app.core.db import PostgresCheck, create_engine, create_sessionmaker
from app.core.errors import register_error_handlers
from app.core.health import HealthCheck
from app.core.health import router as health_router
from app.core.logging import configure_logging
from app.core.request_context import RequestContextMiddleware

# Everything is served under /api: Caddy sends /api/* here and everything else
# to the web app. Versioned business endpoints will live under /api/v1.
API_PREFIX = "/api"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings)

    # One connection pool per app. Creating it doesn't connect yet.
    engine = create_engine(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # Code before `yield` runs when the server starts, after it when it stops.
        yield
        # Close pooled connections cleanly so Postgres isn't left with stale ones.
        await engine.dispose()

    app = FastAPI(
        lifespan=lifespan,
        title=settings.app_name,
        version=settings.git_sha,
        # The OpenAPI schema is the contract the web app's types are generated from.
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
        debug=settings.debug,
    )

    # Shared objects live on app.state so routes and tests can reach them
    # without global variables.
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessionmaker = create_sessionmaker(engine)
    health_checks: dict[str, HealthCheck] = {"postgres": PostgresCheck(engine)}
    app.state.health_checks = health_checks

    register_error_handlers(app)
    app.add_middleware(RequestContextMiddleware)

    app.include_router(health_router, prefix=API_PREFIX)
    return app
