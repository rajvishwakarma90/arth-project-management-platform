"""
API TESTS for project members.
    list   -> members only
    add    -> owner only, by email
    remove -> owner only, owner can't be removed, removed user's tasks get unassigned
"""

import pytest

from app.models import Notification, Task


@pytest.fixture
def owner(create_user):
    return create_user(name="Owner", email="owner@test.com")


@pytest.fixture
def teammate(create_user):
    return create_user(name="Teammate", email="teammate@test.com")


@pytest.fixture
def outsider(create_user):
    return create_user(name="Outsider", email="outsider@test.com")


@pytest.fixture
def project_id(client, owner):
    _, headers = owner
    return client.post("/api/projects", json={"name": "Website"}, headers=headers).json()["data"]["id"]


def members_url(project_id: int) -> str:
    return f"/api/projects/{project_id}/members"


# ---------------------------------------------------------------------------
# Add
# ---------------------------------------------------------------------------
def test_owner_can_add_member_by_email(client, owner, teammate, project_id):
    teammate_id, teammate_headers = teammate
    _, headers = owner
    response = client.post(members_url(project_id), json={"email": "TEAMMATE@test.com"}, headers=headers)
    assert response.status_code == 201
    assert response.json()["data"]["user_id"] == teammate_id
    assert response.json()["data"]["is_owner"] is False

    # the new member can now view the project
    assert client.get(f"/api/projects/{project_id}", headers=teammate_headers).status_code == 200


def test_added_member_gets_notification(client, db_session, owner, teammate, project_id):
    teammate_id, teammate_headers = teammate
    _, headers = owner
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=headers)

    db_session.expire_all()
    sent = db_session.query(Notification).filter(Notification.event_type == "member_added").all()
    assert len(sent) == 1                                  # only the new member, not the owner
    assert sent[0].user_id == teammate_id
    assert sent[0].recipient_email == "teammate@test.com"
    assert sent[0].subject == "[ARTH PM] You were added to project: Website"
    assert "Owner added you to the project \"Website\"" in sent[0].body
    assert sent[0].task_id is None                         # about a project, not a task
    assert sent[0].project_id == project_id                # -> "Open project" link in the app
    assert "Log in" not in sent[0].body                    # reads well in the app too (already logged in)

    # it also shows up in the new member's in-app notifications
    items = client.get("/api/notifications", headers=teammate_headers).json()["data"]["items"]
    assert [n["event_type"] for n in items] == ["member_added"]
    assert items[0]["project_id"] == project_id


def test_failed_add_sends_no_notification(client, db_session, owner, teammate, project_id):
    _, headers = owner
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=headers)
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=headers)  # 409 duplicate
    db_session.expire_all()
    assert db_session.query(Notification).filter(Notification.event_type == "member_added").count() == 1


def test_add_same_member_twice_returns_409(client, owner, teammate, project_id):
    _, headers = owner
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=headers)
    response = client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=headers)
    assert response.status_code == 409


def test_add_unknown_email_returns_404(client, owner, project_id):
    _, headers = owner
    response = client.post(members_url(project_id), json={"email": "nobody@test.com"}, headers=headers)
    assert response.status_code == 404


def test_member_cannot_add_members(client, owner, teammate, outsider, project_id):
    _, owner_headers = owner
    _, teammate_headers = teammate
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=owner_headers)

    response = client.post(members_url(project_id), json={"email": "outsider@test.com"}, headers=teammate_headers)
    assert response.status_code == 403


def test_add_member_to_missing_project_returns_404(client, owner):
    _, headers = owner
    assert client.post(members_url(9999), json={"email": "x@test.com"}, headers=headers).status_code == 404


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------
def test_members_can_list_members(client, owner, teammate, project_id):
    _, owner_headers = owner
    _, teammate_headers = teammate
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=owner_headers)

    response = client.get(members_url(project_id), headers=teammate_headers)
    assert response.status_code == 200
    members = response.json()["data"]
    assert len(members) == 2
    assert members[0]["is_owner"] is True  # owner listed first


def test_outsider_cannot_list_members(client, outsider, project_id):
    _, headers = outsider
    assert client.get(members_url(project_id), headers=headers).status_code == 403


# ---------------------------------------------------------------------------
# Remove
# ---------------------------------------------------------------------------
def test_owner_can_remove_member(client, owner, teammate, project_id):
    teammate_id, teammate_headers = teammate
    _, headers = owner
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=headers)

    response = client.delete(f"{members_url(project_id)}/{teammate_id}", headers=headers)
    assert response.status_code == 200
    # removed user loses access
    assert client.get(f"/api/projects/{project_id}", headers=teammate_headers).status_code == 403


def test_owner_cannot_be_removed(client, owner, project_id):
    owner_id, headers = owner
    response = client.delete(f"{members_url(project_id)}/{owner_id}", headers=headers)
    assert response.status_code == 422


def test_remove_non_member_returns_404(client, owner, outsider, project_id):
    outsider_id, _ = outsider
    _, headers = owner
    assert client.delete(f"{members_url(project_id)}/{outsider_id}", headers=headers).status_code == 404


def test_member_cannot_remove_members(client, owner, teammate, project_id):
    owner_id, owner_headers = owner
    teammate_id, teammate_headers = teammate
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=owner_headers)
    assert client.delete(f"{members_url(project_id)}/{teammate_id}", headers=teammate_headers).status_code == 403


def test_removing_member_unassigns_their_tasks(client, db_session, owner, teammate, project_id):
    owner_id, headers = owner
    teammate_id, _ = teammate
    client.post(members_url(project_id), json={"email": "teammate@test.com"}, headers=headers)
    db_session.add(Task(project_id=project_id, title="Fix bug", created_by=owner_id, assignee_id=teammate_id))
    db_session.commit()

    client.delete(f"{members_url(project_id)}/{teammate_id}", headers=headers)

    db_session.expire_all()
    task = db_session.query(Task).one()
    assert task.assignee_id is None  # unassigned, not deleted
