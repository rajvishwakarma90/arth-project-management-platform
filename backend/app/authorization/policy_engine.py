"""
The POLICY ENGINE - the single front door for every permission check.

HOW IT IS USED (in a service):

    authorize(current_user, Action.PROJECT_DELETE, project)
    db.delete(project)          # only reached if allowed

HOW IT WORKS:

    app starts -> policies.json is loaded and validated (policy_loader.py)

    authorize(user, action, resource)
          |
          v
    POLICIES[action]  -> the list of rules for this action
          |
          v
    check each rule in order (ALL must pass):
        "any_of"          -> at least one condition true?   (conditions.py)
        "required_fields" -> are these task fields filled?
          |
     all passed? ---yes---> return (code continues)
          |
          no (first failing rule)
          |
     business rule? --yes--> raise BusinessRuleError  (422)
          |
          no ---------------> raise ForbiddenError     (403)

WHY CENTRALIZED + CONFIGURABLE?
  * Routes and services never write "if project.owner_id == user.id" themselves.
  * All rules live in ONE file (policies.json) -> easy to read and change
    without touching Python code. Set POLICY_FILE in .env to use another file.
  * Unknown actions are DENIED by default, never silently allowed.
"""

import logging
from typing import Any

from app.authorization.actions import Action
from app.authorization.conditions import CONDITIONS
from app.authorization.decision import Decision, allow, deny, deny_business_rule
from app.authorization.policy_loader import Rule, load_policies
from app.core.config import settings
from app.core.exceptions import BusinessRuleError, ForbiddenError
from app.models import User

logger = logging.getLogger("app.authorization")

# Loaded ONCE when the app starts. A bad file stops the app right here
# with a clear PolicyConfigError, instead of failing later on a request.
POLICIES: dict[Action, list[Rule]] = load_policies(settings.POLICY_FILE or None)


def _is_empty(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def evaluate_rules(rules: list[Rule], user: User, resource: Any) -> Decision:
    """Check the rules one by one. The first rule that fails decides the answer."""
    for rule in rules:
        if rule.any_of:
            passed = any(CONDITIONS[name](user, resource) for name in rule.any_of)
            message = rule.deny_message
        else:  # required_fields rule
            missing = [field for field in rule.required_fields if _is_empty(getattr(resource, field, None))]
            passed = not missing
            message = rule.deny_message.replace("{missing}", ", ".join(missing))

        if not passed:
            return deny_business_rule(message) if rule.is_business_rule else deny(message)
    return allow()


def check(user: User, action: Action, resource: Any) -> Decision:
    """Ask the policy and return its Decision (never raises for a denial).
    Useful when we only want a yes/no, e.g. to tell the frontend which
    buttons to show."""
    rules = POLICIES.get(action)
    if not rules:
        # Safety: an action with no rule is DENIED, never silently allowed.
        logger.error("No policy registered for action %s", action)
        return Decision(allowed=False, reason="Action is not permitted")
    return evaluate_rules(rules, user, resource)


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
