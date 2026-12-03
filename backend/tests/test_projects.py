"""
API TESTS for the Project endpoints, including the PBAC rules:
    view   -> members only
    update -> owner only
    delete -> owner only
"""

import pytest

from app.models import ProjectMember, Task


@pytest.fixture
def owner(create_user):
    return create_user(name="Owner", email="owner@test.com")


@pytest.fixture
def other(create_user):
    return create_user(name="Other", email="other@test.com")


@pytest.fixture
def project(client, owner):
    _, headers = owner
    response = client.post("/api/projects", json={"name": "Website", "description": "New site"}, headers=headers)
    return response.json()["data"]


def add_member(db_session, project_id: int, user_id: int):
    """Member APIs come in the next step, so for now we insert directly."""
    db_session.add(ProjectMember(project_id=project_id, user_id=user_id))
    db_session.commit()


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
def test_create_project_makes_user_owner_and_member(client, owner):
    owner_id, headers = owner
    response = client.post("/api/projects", json={"name": "  Mobile App  "}, headers=headers)
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["name"] == "Mobile App"        # spaces trimmed
    assert data["owner"]["id"] == owner_id
    assert data["is_owner"] is True
    assert data["member_count"] == 1           # owner auto-added as member
    assert data["completed_task_count"] == 0
    assert data["members_preview"][0]["id"] == owner_id


def test_times_are_sent_as_utc(client, project):
    # Times must carry a timezone ("Z" = UTC). Without it the browser treats
    # them as local time and shows them 5:30 hours early in India.
    assert project["created_at"].endswith("Z")
    assert project["updated_at"].endswith("Z")


def test_create_project_requires_login(client):
    assert client.post("/api/projects", json={"name": "Website"}).status_code == 401


def test_create_project_with_short_name_returns_422(client, owner):
    _, headers = owner
    response = client.post("/api/projects", json={"name": "A"}, headers=headers)
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# List (search + pagination)
# ---------------------------------------------------------------------------
def test_list_shows_only_my_projects(client, owner, other, project):
    _, other_headers = other
    response = client.get("/api/projects", headers=other_headers)
    assert response.json()["data"]["total"] == 0


def test_list_includes_projects_where_i_am_member(client, db_session, other, project):
    other_id, other_headers = other
    add_member(db_session, project["id"], other_id)
    data = client.get("/api/projects", headers=other_headers).json()["data"]
    assert data["total"] == 1
    assert data["items"][0]["is_owner"] is False


def test_list_search_and_pagination(client, owner):
    _, headers = owner
    for name in ["Alpha web", "Beta web", "Gamma app"]:
        client.post("/api/projects", json={"name": name}, headers=headers)

    data = client.get("/api/projects?search=WEB&page=1&limit=1", headers=headers).json()["data"]
    assert data["total"] == 2            # case-insensitive search
    assert data["total_pages"] == 2
    assert len(data["items"]) == 1       # only 1 per page


def test_list_rejects_invalid_page(client, owner):
    _, headers = owner
    assert client.get("/api/projects?page=0", headers=headers).status_code == 422


# ---------------------------------------------------------------------------
# View (PBAC: members only)
# ---------------------------------------------------------------------------
def test_owner_can_view_project(client, owner, project):
    _, headers = owner
    assert client.get(f"/api/projects/{project['id']}", headers=headers).status_code == 200


def test_member_can_view_project(client, db_session, other, project):
    other_id, other_headers = other
    add_member(db_session, project["id"], other_id)
    assert client.get(f"/api/projects/{project['id']}", headers=other_headers).status_code == 200


def test_non_member_cannot_view_project(client, other, project):
    _, other_headers = other
    response = client.get(f"/api/projects/{project['id']}", headers=other_headers)
    assert response.status_code == 403
    assert response.json()["success"] is False


def test_view_missing_project_returns_404(client, owner):
    _, headers = owner
    assert client.get("/api/projects/9999", headers=headers).status_code == 404


# ---------------------------------------------------------------------------
# Update (PBAC: owner only)
# ---------------------------------------------------------------------------
def test_owner_can_update_project(client, owner, project):
    _, headers = owner
    response = client.put(f"/api/projects/{project['id']}", json={"name": "Website v2"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Website v2"
    assert response.json()["data"]["description"] == "New site"  # unchanged


def test_member_cannot_update_project(client, db_session, other, project):
    other_id, other_headers = other
    add_member(db_session, project["id"], other_id)
    response = client.put(f"/api/projects/{project['id']}", json={"name": "Hacked"}, headers=other_headers)
    assert response.status_code == 403


def test_update_with_empty_body_returns_422(client, owner, project):
    _, headers = owner
    assert client.put(f"/api/projects/{project['id']}", json={}, headers=headers).status_code == 422


# ---------------------------------------------------------------------------
# Delete (PBAC: owner only)
# ---------------------------------------------------------------------------
def test_member_cannot_delete_project(client, db_session, other, project):
    other_id, other_headers = other
    add_member(db_session, project["id"], other_id)
    assert client.delete(f"/api/projects/{project['id']}", headers=other_headers).status_code == 403


def test_owner_can_delete_project_and_its_tasks_are_removed(client, db_session, owner, project):
    owner_id, headers = owner
    db_session.add(Task(project_id=project["id"], title="Task 1", created_by=owner_id))
    db_session.commit()

    assert client.delete(f"/api/projects/{project['id']}", headers=headers).status_code == 200
    assert client.get(f"/api/projects/{project['id']}", headers=headers).status_code == 404
    db_session.expire_all()
    assert db_session.query(Task).count() == 0  # cascade delete worked
