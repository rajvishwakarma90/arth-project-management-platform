"""
Dashboard endpoint.

    GET /api/dashboard/stats    numbers for the logged-in user's projects

No PBAC policy needed: every count is limited to the user's own projects
inside the query itself.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.common import ApiResponse
from app.schemas.dashboard import DashboardStats
from app.services import dashboard_service

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=ApiResponse[DashboardStats])
def get_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return ApiResponse(message="Dashboard stats fetched", data=dashboard_service.get_stats(db, current_user))
