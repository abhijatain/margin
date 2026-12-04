"""``GET /api/health``: is this instance able to serve requests?

Used by Docker health checks, the deploy script (it waits for "ok" before
switching traffic) and the uptime monitor. It needs no login and must never
return business data.

Checks are registered on ``app.state.health_checks``. This PR has none yet;
the database PR adds Postgres and the background-jobs PR adds Redis.
"""

from collections.abc import Awaitable, Callable
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.core.config import Settings

# A check returns True when its dependency is reachable. It should be quick
# (well under a second) and must not raise: return False instead.
HealthCheck = Callable[[], Awaitable[bool]]

# The result of one check, as shown in the response.
CheckStatus = Literal["ok", "failing"]

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    version: str
    checks: dict[str, CheckStatus]


@router.get("/health", response_model=HealthResponse)
async def health(request: Request, response: Response) -> HealthResponse:
    checks: dict[str, HealthCheck] = request.app.state.health_checks
    settings: Settings = request.app.state.settings

    # Annotated explicitly: without it, some type checkers (Pyright) widen the
    # values to plain `str`, which no longer matches `CheckStatus`.
    results: dict[str, CheckStatus] = {
        name: ("ok" if await check() else "failing") for name, check in checks.items()
    }
    healthy = all(result == "ok" for result in results.values())

    # 503 tells load balancers and the deploy script "don't send traffic here yet".
    response.status_code = 200 if healthy else 503
    return HealthResponse(
        status="ok" if healthy else "unavailable",
        version=settings.git_sha,
        checks=results,
    )
