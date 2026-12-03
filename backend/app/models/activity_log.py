"""
ACTIVITY LOG - a read-only history of what happened in each project.

Assignment bonus 20.3 "Activity Timeline" (project created, member added,
task created, task assigned, task status changed) plus "Audit Logging"
(project deleted, task deleted, member removed).

Two tables:

  activity_logs          one row per event: WHO did WHAT, WHEN.
                         Names are COPIED into the row (project name, task
                         title, member name), so the entry still reads
                         correctly after the project / task is deleted.

  activity_log_viewers   WHO may see that event in their personal feed.
                         When the event happens, every member of the project
                         AT THAT MOMENT gets a row. That's how a former member
                         still sees "project deleted", and a removed member
                         sees their own removal - without seeing anything new
                         after they left.

Nobody can edit or delete a log entry through the API (that's the point of
an audit log). If a project or task is deleted, the link to it becomes
empty (SET NULL) but the entry stays.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(primary_key=True)

    # What happened, e.g. "task_status_changed" (see ActivityAction in enums.py)
    action: Mapped[str] = mapped_column(String(50), nullable=False)

    # The project it happened in. SET NULL when the project is deleted -
    # project_name below still tells us which one it was.
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True
    )
    project_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Who did it (copy of the name in case the user is ever removed)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_name: Mapped[str] = mapped_column(String(100), nullable=False)

    # The task it is about (if any). SET NULL when the task is deleted.
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), index=True, nullable=True
    )

    # Name of the thing it happened TO: a task title or a member's name
    target_name: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Extra detail, e.g. "Todo -> In Progress" or "Bob"
    details: Mapped[str | None] = mapped_column(String(300), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True, nullable=False
    )

    def __repr__(self) -> str:
        return f"<ActivityLog id={self.id} action={self.action}>"


class ActivityLogViewer(Base):
    """Who may see one activity entry in their feed (see the module docstring)."""

    __tablename__ = "activity_log_viewers"

    # The pair (activity, user) is the primary key -> no duplicates possible.
    activity_id: Mapped[int] = mapped_column(
        ForeignKey("activity_logs.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
