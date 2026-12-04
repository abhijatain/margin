"""Per-request context: request ID, access log, and the last-resort error handler.

Written as plain ASGI middleware (not Starlette's ``BaseHTTPMiddleware``) so it
works with streaming responses, which chat replies will use later.

For every HTTP request it:

1. takes the ``X-Request-ID`` header from Caddy or the client, or makes a new one;
2. binds it to the logging context, so every log line for this request carries it;
3. adds it to the response headers, so a user can quote it in a bug report;
4. writes one access log line with method, path, status and duration;
5. turns any unexpected exception into a standard 500 error and logs it
   **once, here** (the "log errors at the edge" rule).
"""

import json
import re
import time
import uuid

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_body

logger = structlog.get_logger("app.request")

REQUEST_ID_HEADER = "x-request-id"
# Accept incoming IDs only if they look safe to log: short, letters/digits/-/_.
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _incoming_request_id(scope: Scope) -> str | None:
    for name, value in scope.get("headers", []):
        if name == REQUEST_ID_HEADER.encode():
            candidate = value.decode("latin-1")
            return candidate if _VALID_REQUEST_ID.match(candidate) else None
    return None


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":  # e.g. lifespan events: nothing to do
            await self.app(scope, receive, send)
            return

        request_id = _incoming_request_id(scope) or uuid.uuid4().hex
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        started = time.perf_counter()
        status_code = 500
        response_started = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                headers = list(message.get("headers", []))
                headers.append((REQUEST_ID_HEADER.encode(), request_id.encode()))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            # Something nobody planned for. Log the full traceback once, here,
            # and give the client a generic message: internal details (SQL,
            # file paths, secrets) must never reach the response.
            logger.exception("unhandled_error", method=scope["method"], path=scope["path"])
            if response_started:
                raise  # too late to send a clean error; the server closes the connection
            await _send_internal_error(send, request_id)
            status_code = 500
        finally:
            logger.info(
                "request",
                method=scope["method"],
                path=scope["path"],
                status=status_code,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
            )
            structlog.contextvars.clear_contextvars()


async def _send_internal_error(send: Send, request_id: str) -> None:
    body = json.dumps(
        error_body("internal_error", "Something went wrong on our side. Please try again.")
    ).encode()
    await send(
        {
            "type": "http.response.start",
            "status": 500,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
                (REQUEST_ID_HEADER.encode(), request_id.encode()),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})
