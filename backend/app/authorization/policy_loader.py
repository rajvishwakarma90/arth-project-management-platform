"""
Reads the access rules from policies.json and CHECKS them before use.

FILE FORMAT
-----------
    {
      "<action>": [ rule, rule, ... ],      <- ALL rules must pass (AND)
      ...
    }

A rule is one of these two shapes:

    { "any_of": ["cond_a", "cond_b"], "deny": "message" }
        passes if AT LEAST ONE condition is true (OR)

    { "required_fields": ["title", "description"], "deny": "Missing: {missing}" }
        passes if every listed task field has a value;
        {missing} in the message is replaced with the empty fields

Optional on any rule:
    "error": "forbidden"      -> 403 when it fails (default)
    "error": "business_rule"  -> 422 when it fails

WHY VALIDATE?
-------------
A typo in the file (e.g. "is_projet_owner") must NOT silently allow or deny
people. So the file is checked when the app starts, and a bad file stops
the app with a clear error message ("fail fast").
"""

import json
from dataclasses import dataclass
from pathlib import Path

from app.authorization.actions import Action
from app.authorization.conditions import CONDITIONS, TASK_CONDITIONS, TASK_FIELDS

DEFAULT_POLICY_FILE = Path(__file__).parent / "policies.json"

# Actions whose resource is a PROJECT (task:create too, because the task
# does not exist yet). Task-only conditions can't be used for these.
PROJECT_RESOURCE_ACTIONS = {
    Action.PROJECT_VIEW,
    Action.PROJECT_UPDATE,
    Action.PROJECT_DELETE,
    Action.PROJECT_MANAGE_MEMBERS,
    Action.TASK_CREATE,
    Action.DOCUMENT_VIEW,
    Action.DOCUMENT_MANAGE,
    Action.ACTIVITY_VIEW,
}


class PolicyConfigError(Exception):
    """The policy file is missing, not valid JSON, or has a wrong rule."""


@dataclass(frozen=True)
class Rule:
    deny_message: str
    is_business_rule: bool = False
    any_of: tuple[str, ...] = ()            # used by "any_of" rules
    required_fields: tuple[str, ...] = ()   # used by "required_fields" rules


def load_policies(path: str | Path | None = None) -> dict[Action, list[Rule]]:
    """Read the JSON file and return {Action: [Rule, ...]}.
    Raises PolicyConfigError with a clear message if anything is wrong."""
    path = Path(path) if path else DEFAULT_POLICY_FILE
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PolicyConfigError(f"Policy file not found: {path}")
    except json.JSONDecodeError as error:
        raise PolicyConfigError(f"Policy file {path} is not valid JSON: {error}")

    if not isinstance(raw, dict):
        raise PolicyConfigError("Policy file must contain a JSON object")

    known_actions = {action.value: action for action in Action}
    policies: dict[Action, list[Rule]] = {}

    for action_name, rules in raw.items():
        if action_name not in known_actions:
            raise PolicyConfigError(f"Unknown action '{action_name}'. Known: {sorted(known_actions)}")
        action = known_actions[action_name]
        if not isinstance(rules, list) or not rules:
            raise PolicyConfigError(f"'{action_name}' must be a non-empty list of rules")
        policies[action] = [_parse_rule(action, index, rule) for index, rule in enumerate(rules)]

    # Every action must have rules. (The engine would deny a missing one
    # anyway, but a forgotten action is almost always a mistake.)
    missing = [action.value for action in Action if action not in policies]
    if missing:
        raise PolicyConfigError(f"No rules defined for: {', '.join(missing)}")

    return policies


def _parse_rule(action: Action, index: int, rule: dict) -> Rule:
    where = f"{action.value} rule #{index + 1}"
    if not isinstance(rule, dict):
        raise PolicyConfigError(f"{where}: must be an object")

    deny = rule.get("deny")
    if not isinstance(deny, str) or not deny.strip():
        raise PolicyConfigError(f"{where}: 'deny' message is required")

    error = rule.get("error", "forbidden")
    if error not in ("forbidden", "business_rule"):
        raise PolicyConfigError(f"{where}: 'error' must be 'forbidden' or 'business_rule'")

    has_any_of = "any_of" in rule
    has_fields = "required_fields" in rule
    if has_any_of == has_fields:  # both or neither
        raise PolicyConfigError(f"{where}: use exactly one of 'any_of' or 'required_fields'")

    is_project_action = action in PROJECT_RESOURCE_ACTIONS

    if has_any_of:
        names = rule["any_of"]
        if not isinstance(names, list) or not names:
            raise PolicyConfigError(f"{where}: 'any_of' must be a non-empty list")
        for name in names:
            if name not in CONDITIONS:
                raise PolicyConfigError(f"{where}: unknown condition '{name}'. Known: {sorted(CONDITIONS)}")
            if is_project_action and name in TASK_CONDITIONS:
                raise PolicyConfigError(f"{where}: '{name}' needs a task, but {action.value} works on a project")
        return Rule(deny_message=deny, is_business_rule=(error == "business_rule"), any_of=tuple(names))

    fields = rule["required_fields"]
    if is_project_action:
        raise PolicyConfigError(f"{where}: 'required_fields' can only be used for task actions")
    if not isinstance(fields, list) or not fields:
        raise PolicyConfigError(f"{where}: 'required_fields' must be a non-empty list")
    for field in fields:
        if field not in TASK_FIELDS:
            raise PolicyConfigError(f"{where}: unknown task field '{field}'. Known: {sorted(TASK_FIELDS)}")
    return Rule(deny_message=deny, is_business_rule=(error == "business_rule"), required_fields=tuple(fields))
