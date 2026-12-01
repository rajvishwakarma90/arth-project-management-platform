"""
The ANSWER a policy gives: allowed or denied (and why).

Policies do NOT raise errors themselves. They only return a Decision.
That keeps them pure, simple functions that are very easy to unit-test:

    decision = can_delete_project(user, project)
    assert decision.allowed is False

The policy engine (policy_engine.py) is the one place that turns a
"denied" Decision into an HTTP error.

TWO KINDS OF "NO"
-----------------
  * permission denied  -> 403 Forbidden
        "You are not the owner, so you can't delete this project."
  * business rule      -> 422 Unprocessable Entity
        "You ARE allowed to complete tasks, but this task has no assignee yet."
"""

from dataclasses import dataclass


@dataclass(frozen=True)  # frozen = can't be changed after it's created
class Decision:
    allowed: bool
    reason: str = ""
    is_business_rule: bool = False  # True -> 422, False -> 403


# Small helper functions so policies read like plain English:
#     return allow()
#     return deny("Only the project owner can delete this project")
def allow() -> Decision:
    return Decision(allowed=True)


def deny(reason: str) -> Decision:
    return Decision(allowed=False, reason=reason)


def deny_business_rule(reason: str) -> Decision:
    return Decision(allowed=False, reason=reason, is_business_rule=True)
