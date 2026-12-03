"""
NOTIFICATIONS table - a log of every email we tried to send.

Why store them?
  * Proof: we can see exactly who was notified, about what, and when.
  * Debugging: if sending fails, the error is saved in `error`.
  * The user can see their notifications in the app (GET /api/notifications).

Status life cycle:
    pending  --(sent OK)-->      sent
             --(SMTP error)-->   failed
             --(emails off)-->   skipped
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Who receives it. If the user is deleted, their notifications go too.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)

    # Which task it is about. SET NULL: when a task is deleted we still
    # keep the "task deleted" notification, just without the link.
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), index=True, nullable=True
    )

    # Which project it is about - lets the app show an "Open project" link
    # (e.g. for "You were added to project X"). SET NULL if the project is deleted.
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True
    )

    event_type: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g. "task_assigned"
    recipient_email: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # When the user OPENED it in the app. Empty = unread (red badge in the sidebar).
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship()

    def __repr__(self) -> str:
        return f"<Notification id={self.id} event={self.event_type} status={self.status}>"
