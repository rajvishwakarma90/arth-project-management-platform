"""
Policies (rules) about PROJECTS.

Each policy is a small function:   (user, project) -> Decision
It only LOOKS at the data. It never touches HTTP or changes the database.

    Rule from the assignment            Function
    ----------------------------------  ------------------------------
    Project view   -> member only       can_view_project
    Project update -> owner only        can_update_project
    Project delete -> owner only        can_delete_project
    (our assumption) members -> owner   can_manage_members
"""

from app.authorization.decision import Decision, allow, deny
from app.models import Project, User


# ---------------------------------------------------------------------------
# Small reusable checks ("attributes" the policies look at)
# ---------------------------------------------------------------------------
def is_project_owner(user: User, project: Project) -> bool:
    return project.owner_id == user.id


def is_project_member(user: User, project: Project) -> bool:
    # The owner is always added as a member when a project is created,
    # but we also check owner_id so the owner can never be locked out.
    if is_project_owner(user, project):
        return True
    return any(member.user_id == user.id for member in project.members)


# ---------------------------------------------------------------------------
# Policies
# ---------------------------------------------------------------------------
def can_view_project(user: User, project: Project) -> Decision:
    if is_project_member(user, project):
        return allow()
    return deny("Only project members can view this project")


def can_update_project(user: User, project: Project) -> Decision:
    if is_project_owner(user, project):
        return allow()
    return deny("Only the project owner can update this project")


def can_delete_project(user: User, project: Project) -> Decision:
    if is_project_owner(user, project):
        return allow()
    return deny("Only the project owner can delete this project")


def can_manage_members(user: User, project: Project) -> Decision:
    if is_project_owner(user, project):
        return allow()
    return deny("Only the project owner can add or remove members")
