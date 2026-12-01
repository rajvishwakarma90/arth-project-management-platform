"""
PROJECT_MEMBERS table - the "join table" between users and projects.

One user can be in many projects, one project can have many users.
That is a MANY-TO-MANY relationship, and this table stores each pair:

    user_id | project_id
    --------+-----------
       1    |    10        <- user 1 is in project 10
       2    |    10        <- user 2 is also in project 10
       1    |    11        <- user 1 is also in project 11
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ProjectMember(Base):
    __tablename__ = "project_members"

    # The same user cannot be added to the same project twice.
    __table_args__ = (UniqueConstraint("project_id", "user_id", name="uq_project_member"),)

    id: Mapped[int] = mapped_column(primary_key=True)

    # ondelete="CASCADE" -> if the project (or user) is deleted,
    # the database automatically removes these membership rows.
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # ---- Relationships ----
    project: Mapped["Project"] = relationship(back_populates="members")
    user: Mapped["User"] = relationship(back_populates="memberships")
