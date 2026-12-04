"""One error format for the whole API.

Every error response looks like::

    {"error": {"code": "file_too_large", "message": "…", "details": {…}}}

``code`` is stable and machine-readable (the web app switches on it);
``message`` is for people and may change. Business code raises ``AppError``
(or a subclass) and never builds error responses itself.
"""

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    """An expected failure that the client should see, e.g. "file too large".

    Subclass it per case, or raise it directly with a code::

        raise AppError("file_too_large", "Files must be under 10 MB.", status_code=413)
    """

    def __init__(
        self,
        code: str,
        message: str,
        *,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def error_body(code: str, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build the standard error body. Also used by the request middleware for 500s."""
    return {"error": {"code": code, "message": message, "details": details or {}}}


# Stable codes for errors raised by the framework itself (unknown URL, wrong method…).
_HTTP_CODES = {
    404: "not_found",
    405: "method_not_allowed",
}


async def _handle_app_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # registered for AppError only  # noqa: S101
    return JSONResponse(error_body(exc.code, exc.message, exc.details), status_code=exc.status_code)


async def _handle_validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    # Keep only the useful parts of each problem: where it is and what is wrong.
    # The raw "input" is dropped so submitted personal data isn't echoed back.
    problems = [
        {"location": list(err.get("loc", ())), "problem": err.get("msg", "")}
        for err in exc.errors()
    ]
    return JSONResponse(
        error_body("validation_error", "Some fields are missing or invalid.", {"fields": problems}),
        status_code=422,
    )


async def _handle_http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)  # noqa: S101
    code = _HTTP_CODES.get(exc.status_code, "http_error")
    message = HTTPStatus(exc.status_code).phrase
    return JSONResponse(error_body(code, message), status_code=exc.status_code)


def register_error_handlers(app: FastAPI) -> None:
    """Attach the handlers above. Unexpected exceptions are handled by the
    request middleware (``app.core.request_context``), which logs them once."""
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_error)
