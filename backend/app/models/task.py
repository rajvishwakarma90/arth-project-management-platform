"""
TASKS table - each task belongs to one project.

A task has TWO links to the users table:
  created_by  -> who created it (always set)
  assignee_id -> who must do it (can be empty)
"""

from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin
from app.models.enums import TaskPriority, TaskStatus


def _enum_column(enum_class):
    """
    Store an Enum as a plain VARCHAR with a CHECK constraint.
    - native_enum=False   -> works the same on PostgreSQL and SQLite
    - create_constraint   -> the DATABASE itself rejects invalid values
    - values_callable     -> store "In Progress" (the value), not "IN_PROGRESS" (the name)
    """
    return Enum(
        enum_class,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda e: [member.value for member in e],
        name=f"ck_{enum_class.__name__.lower()}",
    )


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)

    # ondelete="SET NULL" -> if the assigned user disappears, the task stays
    # but simply becomes unassigned.
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )

    # index=True on status/priority because we filter by them a lot
    status: Mapped[TaskStatus] = mapped_column(
        _enum_column(TaskStatus), default=TaskStatus.TODO, index=True, nullable=False
    )
    priority: Mapped[TaskPriority] = mapped_column(
        _enum_column(TaskPriority), default=TaskPriority.MEDIUM, index=True, nullable=False
    )

    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # "Deadline approaching" reminder: the due date we ALREADY sent a reminder
    # for. Stops duplicate reminders; if the due date is moved, the two values
    # differ again, so the new date gets its own reminder.
    due_reminder_sent_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # ---- Relationships ----
    project: Mapped["Project"] = relationship(back_populates="tasks")
    # Two relationships point to the same table (users), so we must tell
    # SQLAlchemy which column each one uses.
    creator: Mapped["User"] = relationship(foreign_keys=[created_by])
    assignee: Mapped["User | None"] = relationship(foreign_keys=[assignee_id])

    def __repr__(self) -> str:
        return f"<Task id={self.id} title={self.title} status={self.status}>"
