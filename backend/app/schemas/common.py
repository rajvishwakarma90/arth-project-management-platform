"""
The ONE response shape used by every endpoint.

Success:
    {"success": true,  "message": "Project created", "data": {...}}
Error (built in core/exceptions.py):
    {"success": false, "message": "Project not found", "errors": null}

`Generic[T]` lets us say "ApiResponse whose data is a UserResponse",
so Swagger shows the exact shape of `data` for each endpoint.
"""

from datetime import datetime, timezone
from typing import Annotated, Generic, TypeVar

from pydantic import AfterValidator, BaseModel

T = TypeVar("T")


def _as_utc(value: datetime) -> datetime:
    """All times are saved in UTC. SQLite forgets the timezone and gives back
    a "naive" time (14:50 with no zone). Sent like that, the browser thinks it
    is LOCAL time and shows 14:50 instead of 20:20 in India.
    So: a time without a zone is UTC - say so. PostgreSQL already adds it."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


# Use this instead of `datetime` for every time the API sends back.
# JSON then looks like "2026-12-03T14:50:00Z" and the browser converts
# it to the user's own timezone.
UTCDateTime = Annotated[datetime, AfterValidator(_as_utc)]


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    message: str = "OK"
    data: T | None = None


class PaginatedData(BaseModel, Generic[T]):
    """Used inside `data` for every list endpoint:

    {"items": [...], "total": 42, "page": 2, "limit": 10, "total_pages": 5}
    """

    items: list[T]
    total: int        # how many records match in total (all pages)
    page: int         # current page number (starts at 1)
    limit: int        # records per page
    total_pages: int


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    errors: list | dict | None = None
