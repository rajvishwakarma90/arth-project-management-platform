"""
Import every model here.

Why? SQLAlchemy and Alembic only "know" about a table after its class has
been imported. Importing `app.models` once guarantees every table is
registered on Base.metadata.
"""

from app.models.activity_log import ActivityLog, ActivityLogViewer
from app.models.enums import ActivityAction, DocumentType, TaskPriority, TaskStatus
from app.models.notification import Notification
from app.models.project import Project
from app.models.project_document import ProjectDocument
from app.models.project_member import ProjectMember
from app.models.revoked_token import RevokedToken
from app.models.task import Task
from app.models.user import User

__all__ = [
    "User",
    "Project",
    "ProjectMember",
    "Task",
    "RevokedToken",
    "Notification",
    "ProjectDocument",
    "DocumentType",
    "ActivityLog",
    "ActivityLogViewer",
    "ActivityAction",
    "TaskStatus",
    "TaskPriority",
]
