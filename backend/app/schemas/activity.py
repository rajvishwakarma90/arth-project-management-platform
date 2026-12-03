"""
Response shape for one activity log entry.

The frontend turns these fields into a sentence, for example:
    actor_name="Raj", action="task_status_changed", target_name="Login screen",
    details="Todo -> In Progress"
    -> "Raj moved task "Login screen": Todo -> In Progress"
"""

from pydantic import BaseModel, ConfigDict

from app.schemas.common import UTCDateTime


class ActivityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str                 # e.g. "task_created" (see ActivityAction)
    project_id: int | None      # None = the project was deleted
    project_name: str           # copied at the time, so it survives a delete
    actor_id: int | None
    actor_name: str
    task_id: int | None         # None = no task, or the task was deleted
    target_name: str | None     # task title or member name
    details: str | None         # e.g. "Todo -> In Progress"
    created_at: UTCDateTime
