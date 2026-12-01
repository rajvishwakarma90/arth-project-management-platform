"""
Authentication business logic.

ROUTER vs SERVICE
-----------------
  router  = the "receptionist": receives the HTTP request, calls a service,
            returns the HTTP response. No business rules inside.
  service = the "worker": does the real job (check email, hash password,
            save to DB). Knows nothing about HTTP.

Keeping them separate means the logic can be reused and tested on its own.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import RevokedToken, User
from app.schemas.auth import LoginRequest, RegisterRequest

logger = logging.getLogger(__name__)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def register_user(db: Session, data: RegisterRequest) -> User:
    # 1. Email must be unique
    if get_user_by_email(db, data.email):
        raise ConflictError("An account with this email already exists")

    # 2. Save the user with a HASHED password (never the plain one)
    user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)  # reload to get the id and created_at filled in by the DB

    logger.info("New user registered: id=%s", user.id)
    return user


def login_user(db: Session, data: LoginRequest) -> tuple[User, str, int]:
    user = get_user_by_email(db, data.email)

    # SECURITY: we give the SAME message whether the email is unknown or the
    # password is wrong. Otherwise an attacker could find out which emails
    # are registered ("user enumeration").
    if user is None or not verify_password(data.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")

    token, expires_in = create_access_token(user.id)
    logger.info("User logged in: id=%s", user.id)
    return user, token, expires_in


def logout_user(db: Session, token_payload: dict) -> None:
    """Put this token's id (jti) on the revoked list so it can't be used again."""
    revoked = RevokedToken(
        jti=token_payload["jti"],
        user_id=int(token_payload["sub"]),
        expires_at=datetime.fromtimestamp(token_payload["exp"], tz=timezone.utc),
    )
    db.add(revoked)
    db.commit()
    logger.info("User logged out: id=%s", token_payload["sub"])


def is_token_revoked(db: Session, jti: str) -> bool:
    return db.scalar(select(RevokedToken.id).where(RevokedToken.jti == jti)) is not None
