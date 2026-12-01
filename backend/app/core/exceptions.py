"""
Centralized exception handling.

THE IDEA
--------
Services never build HTTP responses for errors. They just `raise`:

    raise NotFoundError("Project not found")

and the handlers registered below turn ANY error into the same JSON shape:

    {"success": false, "message": "Project not found", "errors": null}

So error formatting lives in ONE place, and internal details
(stack traces, SQL errors) are logged but never sent to the user.
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.errors")


# ---------------------------------------------------------------------------
# Our own exception classes
# ---------------------------------------------------------------------------
class AppError(Exception):
    """Base class: every custom error has an HTTP status code and a message."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    default_message: str = "Bad request"

    def __init__(self, message: str | None = None, errors: list | dict | None = None):
        self.message = message or self.default_message
        self.errors = errors
        super().__init__(self.message)


class BadRequestError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = "Invalid request"


class UnauthorizedError(AppError):
    """401 - we don't know who you are (missing / invalid / expired token)."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_message = "Authentication required"


class ForbiddenError(AppError):
    """403 - we know who you are, but you are not allowed to do this."""

    status_code = status.HTTP_403_FORBIDDEN
    default_message = "You do not have permission to perform this action"


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Resource not found"


class ConflictError(AppError):
    """409 - e.g. email already registered, user already a member."""

    status_code = status.HTTP_409_CONFLICT
    default_message = "Resource already exists"


class BusinessRuleError(AppError):
    """422 - the request is well-formed but breaks a business rule
    (e.g. trying to complete a task that has no assignee)."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_message = "The request violates a business rule"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _error_json(status_code: int, message: str, errors=None, headers=None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "message": message, "errors": errors},
        headers=headers,
    )


def _format_validation_errors(exc: RequestValidationError) -> list[dict]:
    """Turn pydantic's long error list into simple {field, message} pairs."""
    formatted = []
    for error in exc.errors():
        # loc looks like ("body", "email") -> we show "email"
        location = [str(part) for part in error["loc"] if part not in ("body", "query", "path")]
        # Our own validators produce "Value error, <text>" - keep only <text>
        message = error["msg"].removeprefix("Value error, ")
        formatted.append({"field": ".".join(location) or "request", "message": message})
    return formatted


# ---------------------------------------------------------------------------
# Register all handlers on the FastAPI app (called once in main.py)
# ---------------------------------------------------------------------------
def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        logger.info("%s %s -> %s: %s", request.method, request.url.path, exc.status_code, exc.message)
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return _error_json(exc.status_code, exc.message, exc.errors, headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        # Wrong / missing fields in the request body, query or path
        return _error_json(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Validation failed",
            _format_validation_errors(exc),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException):
        # e.g. 404 for an unknown URL, 405 for a wrong HTTP method
        return _error_json(exc.status_code, str(exc.detail))

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(request: Request, exc: IntegrityError):
        # A database constraint was broken (unique, foreign key...).
        logger.warning("Integrity error on %s %s: %s", request.method, request.url.path, exc.orig)
        return _error_json(status.HTTP_409_CONFLICT, "The request conflicts with existing data")

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, exc: SQLAlchemyError):
        logger.exception("Database error on %s %s", request.method, request.url.path)
        return _error_json(status.HTTP_500_INTERNAL_SERVER_ERROR, "A database error occurred")

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        # Anything we did not expect: log the full stack trace for developers,
        # but show the user only a safe, generic message.
        logger.exception("Unexpected error on %s %s", request.method, request.url.path)
        return _error_json(status.HTTP_500_INTERNAL_SERVER_ERROR, "Something went wrong. Please try again later.")
