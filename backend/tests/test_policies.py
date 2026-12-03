"""
UNIT TESTS for the PBAC policies.

"Unit" = we test the policy functions ALONE:
  * no server, no HTTP, no database
  * we just build plain objects in memory and ask "allowed or not?"

Run them with:   python -m pytest tests/test_policies.py

THE PEOPLE IN OUR TEST STORY
----------------------------
  owner     (id=1) - created the project
  member    (id=2) - member of the project, created the task
  assignee  (id=3) - member of the project, the task is assigned to them
  outsider  (id=4) - NOT a member of the project
"""

import pytest

from app.authorization import Action, authorize, can
from app.core.exceptions import BusinessRuleError, ForbiddenError
from app.models import Project, ProjectMember, Task, TaskStatus, User


# ---------------------------------------------------------------------------
# Fixtures = reusable test data. pytest passes them in by parameter name.
# ---------------------------------------------------------------------------
@pytest.fixture
def owner():
    return User(id=1, name="Owner", email="owner@test.com")


@pytest.fixture
def member():
    return User(id=2, name="Member", email="member@test.com")


@pytest.fixture
def assignee():
    return User(id=3, name="Assignee", email="assignee@test.com")


@pytest.fixture
def outsider():
    return User(id=4, name="Outsider", email="outsider@test.com")


@pytest.fixture
def project():
    project = Project(id=10, name="Website", owner_id=1)
    project.members = [
        ProjectMember(user_id=1),
        ProjectMember(user_id=2),
        ProjectMember(user_id=3),
    ]
    return project


@pytest.fixture
def task(project):
    return Task(
        id=100,
        project=project,
        project_id=project.id,
        title="Build login page",
        description="Form with email and password",
        created_by=2,   # member created it
        assignee_id=3,  # assigned to assignee
        status=TaskStatus.TODO,
    )


# ---------------------------------------------------------------------------
# PROJECT POLICIES
# ---------------------------------------------------------------------------
def test_members_can_view_project(owner, member, project):
    assert can(owner, Action.PROJECT_VIEW, project)
    assert can(member, Action.PROJECT_VIEW, project)


def test_outsider_cannot_view_project(outsider, project):
    assert not can(outsider, Action.PROJECT_VIEW, project)


def test_only_owner_can_update_project(owner, member, project):
    assert can(owner, Action.PROJECT_UPDATE, project)
    assert not can(member, Action.PROJECT_UPDATE, project)


def test_only_owner_can_delete_project(owner, member, outsider, project):
    assert can(owner, Action.PROJECT_DELETE, project)
    assert not can(member, Action.PROJECT_DELETE, project)
    assert not can(outsider, Action.PROJECT_DELETE, project)


def test_only_owner_can_manage_members(owner, member, project):
    assert can(owner, Action.PROJECT_MANAGE_MEMBERS, project)
    assert not can(member, Action.PROJECT_MANAGE_MEMBERS, project)


# ---------------------------------------------------------------------------
# DOCUMENT LINK POLICIES (resource = the project)
# ---------------------------------------------------------------------------
def test_members_can_view_documents(owner, member, outsider, project):
    assert can(owner, Action.DOCUMENT_VIEW, project)
    assert can(member, Action.DOCUMENT_VIEW, project)
    assert not can(outsider, Action.DOCUMENT_VIEW, project)


def test_only_owner_can_manage_documents(owner, member, outsider, project):
    assert can(owner, Action.DOCUMENT_MANAGE, project)
    assert not can(member, Action.DOCUMENT_MANAGE, project)
    assert not can(outsider, Action.DOCUMENT_MANAGE, project)


# ---------------------------------------------------------------------------
# ACTIVITY TIMELINE POLICY (resource = the project)
# ---------------------------------------------------------------------------
def test_members_can_view_activity(owner, member, outsider, project):
    assert can(owner, Action.ACTIVITY_VIEW, project)
    assert can(member, Action.ACTIVITY_VIEW, project)
    assert not can(outsider, Action.ACTIVITY_VIEW, project)


# ---------------------------------------------------------------------------
# TASK POLICIES
# ---------------------------------------------------------------------------
def test_members_can_create_task(member, outsider, project):
    assert can(member, Action.TASK_CREATE, project)
    assert not can(outsider, Action.TASK_CREATE, project)


def test_creator_and_assignee_can_update_task(member, assignee, task):
    assert can(member, Action.TASK_UPDATE, task)    # creator
    assert can(assignee, Action.TASK_UPDATE, task)  # assignee


def test_other_users_cannot_update_task(owner, outsider, task):
    # Even the project OWNER is not creator/assignee of this task -> denied.
    assert not can(owner, Action.TASK_UPDATE, task)
    assert not can(outsider, Action.TASK_UPDATE, task)


def test_owner_can_delete_todo_task(owner, task):
    assert can(owner, Action.TASK_DELETE, task)


def test_owner_cannot_delete_task_that_is_not_todo(owner, task):
    task.status = TaskStatus.IN_PROGRESS
    assert not can(owner, Action.TASK_DELETE, task)


def test_non_owner_cannot_delete_task(member, task):
    assert not can(member, Action.TASK_DELETE, task)


def test_assignee_can_complete_task_with_full_info(assignee, task):
    assert can(assignee, Action.TASK_COMPLETE, task)


def test_cannot_complete_task_without_assignee(member, task):
    task.assignee_id = None
    with pytest.raises(BusinessRuleError) as error:
        authorize(member, Action.TASK_COMPLETE, task)
    assert "assignee" in error.value.message


def test_cannot_complete_task_without_description(member, task):
    task.description = "   "
    with pytest.raises(BusinessRuleError) as error:
        authorize(member, Action.TASK_COMPLETE, task)
    assert "description" in error.value.message


def test_outsider_completing_task_gets_403_not_422(outsider, task):
    # Permission is checked BEFORE business rules.
    with pytest.raises(ForbiddenError):
        authorize(outsider, Action.TASK_COMPLETE, task)


# ---------------------------------------------------------------------------
# ENGINE behaviour
# ---------------------------------------------------------------------------
def test_authorize_returns_quietly_when_allowed(owner, project):
    authorize(owner, Action.PROJECT_DELETE, project)  # no exception = pass


def test_authorize_raises_403_when_denied(member, project):
    with pytest.raises(ForbiddenError) as error:
        authorize(member, Action.PROJECT_DELETE, project)
    assert error.value.status_code == 403
