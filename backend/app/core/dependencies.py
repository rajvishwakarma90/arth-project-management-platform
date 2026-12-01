"""
Reusable FastAPI dependencies for authentication.

HOW IT WORKS
------------
Any route that needs a logged-in user just adds one parameter:

    def list_projects(current_user: User = Depends(get_current_user)):

Before the route runs, FastAPI calls get_current_user(), which:
    1. reads the header      Authorization: Bearer <token>
    2. verifies signature + expiry           (core/security.py)
    3. checks the token was not logged out   (revoked_tokens table)
    4. loads the user from the database
If ANY step fails -> 401 and the route never runs.

This is "dependency injection": the route says WHAT it needs,
FastAPI figures out HOW to provide it. Token checking is written once,
not copied into every endpoint.
"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models import User
from app.services import auth_service

# auto_error=False -> we raise our own 401 with our own JSON format.
# HTTPBearer also adds the "Authorize" button in Swagger UI.
bearer_scheme = HTTPBearer(auto_error=False)


def get_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    if credentials is None:
        raise UnauthorizedError("Authentication token is missing")

    payload = decode_access_token(credentials.credentials)

    if auth_service.is_token_revoked(db, payload["jti"]):
        raise UnauthorizedError("This session has been logged out. Please log in again.")
    return payload


def get_current_user(
    payload: dict = Depends(get_token_payload),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, int(payload["sub"]))
    if user is None:
        # token is valid but the user no longer exists
        raise UnauthorizedError("User for this token no longer exists")
    return user
