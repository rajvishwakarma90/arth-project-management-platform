"""
Fixed lists of allowed values.

Using an Enum instead of free text means a task can NEVER have a status
like "done" or "finished" - only the three values below are possible.
Inheriting from `str` makes them behave like normal strings in JSON.
"""

from enum import Enum


class TaskStatus(str, Enum):
    TODO = "Todo"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class DocumentType(str, Enum):
    SOP = "SOP"      # Standard Operating Procedure - HOW the work is done
    SOW = "SOW"      # Statement of Work - WHAT is delivered (scope, deadlines)
    OTHER = "Other"  # anything else: design files, specs, notes ...


class ActivityAction(str, Enum):
    """Events written to the activity log (shown on the project timeline)."""

    PROJECT_CREATED = "project_created"
    PROJECT_DELETED = "project_deleted"
    MEMBER_ADDED = "member_added"
    MEMBER_REMOVED = "member_removed"
    TASK_CREATED = "task_created"
    TASK_ASSIGNED = "task_assigned"              # assignee changed (or removed)
    TASK_STATUS_CHANGED = "task_status_changed"
    TASK_DELETED = "task_deleted"
