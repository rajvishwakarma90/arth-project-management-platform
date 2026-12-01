"""
Policies (rules) about TASKS.

    Rule from the assignment                              Function
    ----------------------------------------------------  -------------------
    Task create   -> project member                       can_create_task
    Task update   -> task creator OR assignee             can_update_task
    Task delete   -> status is Todo AND project owner     can_delete_task
    Task complete -> has assignee AND required info        can_complete_task
    (our assumption) task view -> project member           can_view_task

Notice that these rules look at ATTRIBUTES (who created it, who it is
assigned to, its status...), not at a role like "admin". That is what
makes this Policy-Based Access Control and not Role-Based.
"""

from app.authorization.decision import Decision, allow, deny, deny_business_rule
from app.authorization.project_policies import is_project_member, is_project_owner
from app.models import Project, Task, TaskStatus, User


def can_create_task(user: User, project: Project) -> Decision:
    # Note: the resource here is the PROJECT, because the task doesn't exist yet.
    if is_project_member(user, project):
        return allow()
    return deny("Only project members can create tasks in this project")


def can_view_task(user: User, task: Task) -> Decision:
    if is_project_member(user, task.project):
        return allow()
    return deny("Only project members can view this task")


def can_update_task(user: User, task: Task) -> Decision:
    is_creator = task.created_by == user.id
    is_assignee = task.assignee_id is not None and task.assignee_id == user.id
    if is_creator or is_assignee:
        return allow()
    return deny("Only the task creator or the assignee can update this task")


def can_delete_task(user: User, task: Task) -> Decision:
    # BOTH conditions must be true.
    if not is_project_owner(user, task.project):
        return deny("Only the project owner can delete tasks")
    if task.status != TaskStatus.TODO:
        return deny("Only tasks with status 'Todo' can be deleted")
    return allow()


def can_complete_task(user: User, task: Task) -> Decision:
    # Step 1 - completing IS an update, so the person must be allowed to update.
    update_decision = can_update_task(user, task)
    if not update_decision.allowed:
        return update_decision  # 403

    # Step 2 - business rules about the task's data -> 422 if broken.
    if task.assignee_id is None:
        return deny_business_rule("A task must have an assignee before it can be completed")

    # "Required information" = a title and a description (our assumption).
    missing = []
    if not (task.title or "").strip():
        missing.append("title")
    if not (task.description or "").strip():
        missing.append("description")
    if missing:
        return deny_business_rule(
            f"Task cannot be completed. Missing required information: {', '.join(missing)}"
        )

    return allow()
