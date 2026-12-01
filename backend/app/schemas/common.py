"""
The ONE response shape used by every endpoint.

Success:
    {"success": true,  "message": "Project created", "data": {...}}
Error (built in core/exceptions.py):
    {"success": false, "message": "Project not found", "errors": null}

`Generic[T]` lets us say "ApiResponse whose data is a UserResponse",
so Swagger shows the exact shape of `data` for each endpoint.
"""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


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
