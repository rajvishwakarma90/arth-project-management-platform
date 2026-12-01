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


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    errors: list | dict | None = None
