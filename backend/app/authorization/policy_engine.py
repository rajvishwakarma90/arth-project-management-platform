"""
The POLICY ENGINE - the single front door for every permission check.

HOW IT IS USED (in a service):

    authorize(current_user, Action.PROJECT_DELETE, project)
    db.delete(project)          # only reached if allowed

HOW IT WORKS:

    authorize(user, action, resource)
          |
          v
    POLICIES[action]  -> finds the right policy function
          |
          v
    policy(user, resource) -> Decision(allowed? reason?)
          |
     allowed? ----yes----> return (code continues)
          |
          no
          |
     business rule? --yes--> raise BusinessRuleError  (422)
          |
          no ---------------> raise ForbiddenError     (403)

WHY CENTRALIZED?
  * Routes and services never write "if project.owner_id == user.id" themselves.
  * All rules live in one folder -> easy to read, change, and test.
  * Adding a new rule = write one function + add one line to POLICIES.
"""

import logging
from typing import Any, Callable

from app.authorization import project_policies, task_policies
from app.authorization.actions import Action
from app.authorization.decision import Decision
from app.core.exceptions import BusinessRuleError, ForbiddenError
from app.models import User

logger = logging.getLogger("app.authorization")

# action  ->  the policy function that decides it
POLICIES: dict[Action, Callable[[User, Any], Decision]] = {
    Action.PROJECT_VIEW: project_policies.can_view_project,
    Action.PROJECT_UPDATE: project_policies.can_update_project,
    Action.PROJECT_DELETE: project_policies.can_delete_project,
    Action.PROJECT_MANAGE_MEMBERS: project_policies.can_manage_members,
    Action.TASK_CREATE: task_policies.can_create_task,
    Action.TASK_VIEW: task_policies.can_view_task,
    Action.TASK_UPDATE: task_policies.can_update_task,
    Action.TASK_DELETE: task_policies.can_delete_task,
    Action.TASK_COMPLETE: task_policies.can_complete_task,
}


def check(user: User, action: Action, resource: Any) -> Decision:
    """Ask the policy and return its Decision (never raises for a denial).
    Useful when we only want a yes/no, e.g. to tell the frontend which
    buttons to show."""
    policy = POLICIES.get(action)
    if policy is None:
        # Safety: an action with no rule is DENIED, never silently allowed.
        logger.error("No policy registered for action %s", action)
        return Decision(allowed=False, reason="Action is not permitted")
    return policy(user, resource)


def can(user: User, action: Action, resource: Any) -> bool:
    return check(user, action, resource).allowed


def authorize(user: User, action: Action, resource: Any) -> None:
    """Allow -> return quietly.  Deny -> raise 403 or 422."""
    decision = check(user, action, resource)
    if decision.allowed:
        return

    logger.info(
        "Access denied: user=%s action=%s resource=%s#%s reason=%s",
        user.id, action.value, type(resource).__name__, getattr(resource, "id", None), decision.reason,
    )
    if decision.is_business_rule:
        raise BusinessRuleError(decision.reason)
    raise ForbiddenError(decision.reason)
