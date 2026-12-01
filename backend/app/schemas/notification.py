"""
Response shape for a notification (what the user sees in the app).
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int | None
    event_type: str
    subject: str
    body: str
    status: str  # pending / sent / failed / skipped
    created_at: datetime
    sent_at: datetime | None
