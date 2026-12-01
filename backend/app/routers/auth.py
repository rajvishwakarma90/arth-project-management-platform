"""
Authentication endpoints.

    POST /api/auth/register   create an account
    POST /api/auth/login      get a JWT token
    POST /api/auth/logout     revoke the current token
    GET  /api/auth/me         who am I? (needs token)
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_token_payload
from app.database.connection import get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.schemas.common import ApiResponse
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=ApiResponse[UserResponse], status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    user = auth_service.register_user(db, data)
    return ApiResponse(message="Registration successful", data=UserResponse.model_validate(user))


@router.post("/login", response_model=ApiResponse[TokenResponse])
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user, token, expires_in = auth_service.login_user(db, data)
    return ApiResponse(
        message="Login successful",
        data=TokenResponse(access_token=token, expires_in=expires_in, user=UserResponse.model_validate(user)),
    )


@router.post("/logout", response_model=ApiResponse[None])
def logout(payload: dict = Depends(get_token_payload), db: Session = Depends(get_db)):
    auth_service.logout_user(db, payload)
    return ApiResponse(message="Logged out successfully")


@router.get("/me", response_model=ApiResponse[UserResponse])
def me(current_user: User = Depends(get_current_user)):
    return ApiResponse(message="Current user", data=UserResponse.model_validate(current_user))
