"""
REVOKED_TOKENS table - our "logout list".

PROBLEM: a JWT is valid until it expires. The server does not store it,
so "logging out" on the frontend alone would leave the token usable.

SOLUTION: on logout we save the token's unique id (jti) here.
Every request checks this table; if the jti is listed -> 401.
We store only the jti (a random id), never the token itself.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    jti: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # When the token would have expired anyway. After this time the row is
    # no longer needed and can be cleaned up.
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
