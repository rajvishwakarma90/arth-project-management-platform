"""
Security helpers: password hashing and JWT tokens.

PASSWORD HASHING (bcrypt)
-------------------------
    "MyPass123"  --hash-->  "$2b$12$Kx9...long random-looking string"

* A hash is ONE-WAY: you cannot turn it back into the password.
* bcrypt adds a random "salt", so two users with the same password get
  different hashes.
* bcrypt is deliberately SLOW, which makes guessing millions of passwords hard.
* To check a login we hash the typed password the same way and compare.

JWT (JSON Web Token)
--------------------
A JWT has 3 parts separated by dots:   HEADER . PAYLOAD . SIGNATURE

    payload = {"sub": "5", "iat": ..., "exp": ..., "jti": "a1b2..."}

* sub  = subject  -> which user this token belongs to (user id)
* iat  = issued at  -> when it was created
* exp  = expires   -> after this time the token is rejected
* jti  = JWT id    -> unique id of this token, used for logout (revocation)

The SIGNATURE is made with our SECRET_KEY. If anyone changes the payload
(e.g. sub "5" -> "6"), the signature no longer matches and we reject it.
NOTE: the payload is only encoded, NOT encrypted - never put passwords in it.
"""

import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings
from app.core.exceptions import UnauthorizedError


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------
def hash_password(plain_password: str) -> str:
    # random salt, includes the "cost" (slowness) factor: 12 = 2^12 rounds
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


# ---------------------------------------------------------------------------
# JWT tokens
# ---------------------------------------------------------------------------
def create_access_token(user_id: int) -> tuple[str, int]:
    """
    Create a signed token for this user.
    Returns (token, expires_in_seconds).
    """
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": str(user_id),          # JWT standard says "sub" should be a string
        "iat": now,
        "exp": now + expires_delta,
        "jti": uuid.uuid4().hex,      # random unique id for this token
        "type": "access",
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict:
    """
    Verify the signature and expiry, then return the payload.
    Raises UnauthorizedError (401) if anything is wrong.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],  # only accept the algorithm we use
            options={"require": ["sub", "exp", "iat", "jti"]},
        )
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Your session has expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Invalid authentication token")

    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid authentication token")
    return payload
