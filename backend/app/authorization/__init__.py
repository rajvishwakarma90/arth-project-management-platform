"""
Centralized Policy-Based Access Control (PBAC).

Other code only needs this one import:

    from app.authorization import Action, authorize
"""

from app.authorization.actions import Action
from app.authorization.policy_engine import authorize, can, check

__all__ = ["Action", "authorize", "can", "check"]
