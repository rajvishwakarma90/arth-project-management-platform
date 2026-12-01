"""
Base classes shared by all database models (tables).
"""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    Every model (User, Project, ...) inherits from this class.
    SQLAlchemy collects all of them in `Base.metadata`, which Alembic
    later reads to generate the CREATE TABLE migrations.
    """


class TimestampMixin:
    """
    A "mixin" = a small reusable piece we add to models.
    Any model that inherits it automatically gets created_at and updated_at.
    """

    # server_default=func.now() -> the DATABASE fills in the current time on INSERT
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # onupdate=func.now() -> SQLAlchemy refreshes the time on every UPDATE
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
