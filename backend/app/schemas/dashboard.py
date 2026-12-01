"""
Response shape for the dashboard.
"""

from pydantic import BaseModel


class TasksByStatus(BaseModel):
    todo: int
    in_progress: int
    completed: int


class TasksByPriority(BaseModel):
    low: int
    medium: int
    high: int


class DashboardStats(BaseModel):
    # ---- required by the assignment ----
    total_projects: int      # projects I am a member of (owned + joined)
    active_projects: int     # of those, projects with at least one unfinished task
    total_tasks: int         # tasks in my projects
    completed_tasks: int     # status = Completed
    pending_tasks: int       # status != Completed (Todo + In Progress)

    # ---- extras that make the dashboard more useful ----
    owned_projects: int
    my_open_tasks: int       # unfinished tasks assigned to me
    overdue_tasks: int       # unfinished tasks whose due date has passed
    completion_rate: float   # completed / total * 100, rounded to 1 decimal
    tasks_by_status: TasksByStatus
    tasks_by_priority: TasksByPriority
