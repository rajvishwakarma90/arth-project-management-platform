"""
Request / response shapes for TASKS.
"""

from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models import TaskPriority, TaskStatus
from app.schemas.common import UTCDateTime
from app.schemas.project import UserSummary


def _clean_title(value: str) -> str:
    value = value.strip()
    if len(value) < 2:
        raise ValueError("Title must be at least 2 characters")
    return value


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------
class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200, examples=["Build login page"])
    description: str = Field(default="", max_length=5000, examples=["Email + password form with validation"])
    assignee_id: int | None = Field(default=None, examples=[2], description="Must be a project member")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM)
    # REQUIRED: the assignment lists "Assignee ID (optional)" but "Due date"
    # without "(optional)", so every new task must have a deadline.
    due_date: date = Field(examples=["2026-12-31"])
    # NOTE: no "status" here - every new task starts as "Todo".

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _clean_title(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return value.strip()


class TaskUpdate(BaseModel):
    """Send only the fields you want to change.

    Special case: "assignee_id": null  -> UNASSIGN the task
    That's different from not sending the field at all (= keep as is).
    We tell the two apart with `exclude_unset=True` in the service.
    The due date can be changed but not removed (it is required).
    """

    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    assignee_id: int | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return None if value is None else _clean_title(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return None if value is None else value.strip()

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_fields_set:  # the set of fields the client actually sent
            raise ValueError("Send at least one field to update")
        # These can't be "removed", only changed
        for field in ("title", "description", "priority", "status", "due_date"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class TaskStatusUpdate(BaseModel):
    status: TaskStatus = Field(examples=["In Progress"])


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------
class TaskPermissions(BaseModel):
    """What the CURRENT user may do with this task (computed by the PBAC
    engine). The frontend uses it to show / hide buttons - but the backend
    still checks again on every request."""

    can_update: bool
    can_delete: bool
    can_complete: bool


class TaskResponse(BaseModel):
    id: int
    project_id: int
    project_name: str
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    is_overdue: bool
    creator: UserSummary
    assignee: UserSummary | None
    permissions: TaskPermissions
    created_at: UTCDateTime
    updated_at: UTCDateTime
