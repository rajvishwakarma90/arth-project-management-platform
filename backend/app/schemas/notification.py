"""
Response shape for a notification (what the user sees in the app).
"""

from pydantic import BaseModel, ConfigDict, computed_field

from app.schemas.common import UTCDateTime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int | None
    project_id: int | None  # for an "Open project" link
    event_type: str
    subject: str
    body: str
    status: str  # pending / sent / failed / skipped
    created_at: UTCDateTime
    sent_at: UTCDateTime | None
    read_at: UTCDateTime | None  # None = not opened yet

    @computed_field
    @property
    def is_read(self) -> bool:
        return self.read_at is not None


class UnreadCount(BaseModel):
    unread: int
