"""
Import every model here.

Why? SQLAlchemy and Alembic only "know" about a table after its class has
been imported. Importing `app.models` once guarantees all 4 tables are
registered on Base.metadata.
"""

from app.models.enums import TaskPriority, TaskStatus
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.revoked_token import RevokedToken
from app.models.task import Task
from app.models.user import User

__all__ = ["User", "Project", "ProjectMember", "Task", "RevokedToken", "TaskStatus", "TaskPriority"]
