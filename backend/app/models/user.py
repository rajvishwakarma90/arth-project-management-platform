"""
USERS table - one row per registered person.
"""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # unique=True -> two users can never share an email
    # index=True  -> login looks users up by email, so make that search fast
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    # We NEVER store the real password, only its bcrypt hash.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # ---- Relationships (Python shortcuts, not real columns) ----
    # user.memberships -> list of ProjectMember rows for this user
    memberships: Mapped[list["ProjectMember"]] = relationship(back_populates="user")

    def __repr__(self) -> str:  # nicer output when printing/debugging
        return f"<User id={self.id} email={self.email}>"
