"""
CONDITIONS - the small yes/no checks that policies are built from.

Each condition is a tiny function:   (user, resource) -> True / False
It only LOOKS at the data. It never touches HTTP or changes the database.

The RULES themselves (which conditions an action needs) are NOT written
here. They live in policies.json, for example:

    "task:delete": [
        { "any_of": ["is_project_owner"], "deny": "Only the project owner can delete tasks" },
        { "any_of": ["task_is_todo"],     "deny": "Only tasks with status 'Todo' can be deleted" }
    ]

So: conditions.py = the vocabulary (Python), policies.json = the rules (config).

Notice that the conditions look at ATTRIBUTES (who owns the project, who
created the task, its status...), never at a role like "admin". That is
what makes this Policy-Based Access Control and not Role-Based.
"""

from typing import Any, Callable

from app.models import Project, Task, TaskStatus, User


def _project_of(resource: Any) -> Project:
    """Project actions get a Project; task actions get a Task (which belongs
    to a project). This helper returns the project in both cases."""
    if isinstance(resource, Project):
        return resource
    return resource.project


# ---------------------------------------------------------------------------
# Conditions about the PROJECT (work for a Project or a Task resource)
# ---------------------------------------------------------------------------
def is_project_owner(user: User, resource: Any) -> bool:
    return _project_of(resource).owner_id == user.id


def is_project_member(user: User, resource: Any) -> bool:
    project = _project_of(resource)
    # The owner is always added as a member when a project is created,
    # but we also check owner_id so the owner can never be locked out.
    if project.owner_id == user.id:
        return True
    return any(member.user_id == user.id for member in project.members)


# ---------------------------------------------------------------------------
# Conditions about a TASK (only work when the resource is a Task)
# ---------------------------------------------------------------------------
def is_task_creator(user: User, task: Task) -> bool:
    return task.created_by == user.id


def is_task_assignee(user: User, task: Task) -> bool:
    return task.assignee_id is not None and task.assignee_id == user.id


def task_is_todo(user: User, task: Task) -> bool:
    return task.status == TaskStatus.TODO


def task_has_assignee(user: User, task: Task) -> bool:
    return task.assignee_id is not None


# ---------------------------------------------------------------------------
# The registry: name used in policies.json  ->  the Python function.
# Only names listed here may appear in the JSON file (checked at startup).
# ---------------------------------------------------------------------------
PROJECT_CONDITIONS: dict[str, Callable[[User, Any], bool]] = {
    "is_project_owner": is_project_owner,
    "is_project_member": is_project_member,
}

TASK_CONDITIONS: dict[str, Callable[[User, Any], bool]] = {
    "is_task_creator": is_task_creator,
    "is_task_assignee": is_task_assignee,
    "task_is_todo": task_is_todo,
    "task_has_assignee": task_has_assignee,
}

CONDITIONS = {**PROJECT_CONDITIONS, **TASK_CONDITIONS}

# Task fields that a "required_fields" rule may ask for.
TASK_FIELDS = {"title", "description", "assignee_id", "due_date", "priority"}
