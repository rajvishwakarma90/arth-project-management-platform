"""
API TESTS for the activity log (project timeline + audit history).

    GET /api/projects/{id}/activity -> project members only (PBAC activity:view)
    GET /api/activity               -> my feed: what I could see when it happened

Story:
  owner     creates project "Website" and adds member
  member    creates and works on tasks
  outsider  is NOT a member - must never see anything
"""

from datetime import date, timedelta

import pytest

DUE = (date.today() + timedelta(days=7)).isoformat()


@pytest.fixture
def people(create_user):
    return {
        "owner": create_user(name="Owner", email="owner@test.com"),
        "member": create_user(name="Member", email="member@test.com"),
        "outsider": create_user(name="Outsider", email="outsider@test.com"),
    }


def h(people, who):
    return people[who][1]


def uid(people, who):
    return people[who][0]


@pytest.fixture
def project_id(client, people):
    pid = client.post("/api/projects", json={"name": "Website"}, headers=h(people, "owner")).json()["data"]["id"]
    client.post(f"/api/projects/{pid}/members", json={"email": "member@test.com"}, headers=h(people, "owner"))
    return pid


@pytest.fixture
def task(client, people, project_id):
    """A task created by the member, assigned to the member."""
    response = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "Login page", "description": "Form", "assignee_id": uid(people, "member"), "due_date": DUE},
        headers=h(people, "member"),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def timeline(client, people, who, project_id):
    response = client.get(f"/api/projects/{project_id}/activity", headers=h(people, who))
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def feed(client, people, who):
    response = client.get("/api/activity", headers=h(people, who))
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def actions(items):
    return [item["action"] for item in items]


# ---------------------------------------------------------------------------
# Events are written (newest first)
# ---------------------------------------------------------------------------
def test_project_created_and_member_added_are_logged(client, people, project_id):
    items = timeline(client, people, "owner", project_id)
    assert actions(items) == ["member_added", "project_created"]

    added = items[0]
    assert added["actor_name"] == "Owner"
    assert added["target_name"] == "Member"
    assert added["project_name"] == "Website"
    assert added["created_at"].endswith("Z")  # UTC, like every time in the API


def test_task_created_is_logged_with_assignee(client, people, project_id, task):
    entry = timeline(client, people, "owner", project_id)[0]
    assert entry["action"] == "task_created"
    assert entry["actor_name"] == "Member"
    assert entry["target_name"] == "Login page"
    assert entry["task_id"] == task["id"]
    assert entry["details"] == "Member"  # assigned to


def test_status_change_is_logged_with_old_and_new(client, people, project_id, task):
    client.patch(f"/api/tasks/{task['id']}/status", json={"status": "In Progress"}, headers=h(people, "member"))
    entry = timeline(client, people, "owner", project_id)[0]
    assert entry["action"] == "task_status_changed"
    assert entry["details"] == "Todo -> In Progress"


def test_assign_and_unassign_are_logged(client, people, project_id, task):
    client.put(f"/api/tasks/{task['id']}", json={"assignee_id": uid(people, "owner")}, headers=h(people, "member"))
    entry = timeline(client, people, "owner", project_id)[0]
    assert entry["action"] == "task_assigned"
    assert entry["details"] == "Owner"

    client.put(f"/api/tasks/{task['id']}", json={"assignee_id": None}, headers=h(people, "member"))
    entry = timeline(client, people, "owner", project_id)[0]
    assert entry["action"] == "task_assigned"
    assert entry["details"] is None  # None = unassigned


def test_other_edits_are_not_logged(client, people, project_id, task):
    # Only the events the assignment lists are tracked - a priority change is not one.
    before = len(timeline(client, people, "owner", project_id))
    client.put(f"/api/tasks/{task['id']}", json={"priority": "Low"}, headers=h(people, "member"))
    assert len(timeline(client, people, "owner", project_id)) == before


def test_nothing_changed_writes_nothing(client, people, project_id, task):
    before = len(timeline(client, people, "owner", project_id))
    client.patch(f"/api/tasks/{task['id']}/status", json={"status": "Todo"}, headers=h(people, "member"))
    assert len(timeline(client, people, "owner", project_id)) == before


def test_task_deleted_keeps_the_entry_with_its_title(client, people, project_id, task):
    assert client.delete(f"/api/tasks/{task['id']}", headers=h(people, "owner")).status_code == 200
    items = timeline(client, people, "owner", project_id)
    assert items[0]["action"] == "task_deleted"
    assert items[0]["target_name"] == "Login page"
    # The task row is gone, so every entry about it lost its link - but not its text
    for item in items:
        if item["target_name"] == "Login page":
            assert item["task_id"] is None


def test_member_removed_is_logged(client, people, project_id):
    client.delete(f"/api/projects/{project_id}/members/{uid(people, 'member')}", headers=h(people, "owner"))
    entry = timeline(client, people, "owner", project_id)[0]
    assert entry["action"] == "member_removed"
    assert entry["target_name"] == "Member"


# ---------------------------------------------------------------------------
# A failed or forbidden action writes NO entry (same transaction)
# ---------------------------------------------------------------------------
def test_forbidden_delete_writes_no_entry(client, people, project_id, task):
    client.patch(f"/api/tasks/{task['id']}/status", json={"status": "In Progress"}, headers=h(people, "member"))
    before = len(timeline(client, people, "owner", project_id))
    # Only Todo tasks can be deleted -> 403, and nothing may be logged
    assert client.delete(f"/api/tasks/{task['id']}", headers=h(people, "owner")).status_code == 403
    assert len(timeline(client, people, "owner", project_id)) == before


def test_refused_completion_writes_no_entry(client, people, project_id):
    created = client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "No assignee", "due_date": DUE}, headers=h(people, "member")
    ).json()["data"]
    before = len(timeline(client, people, "owner", project_id))
    response = client.patch(f"/api/tasks/{created['id']}/status", json={"status": "Completed"}, headers=h(people, "member"))
    assert response.status_code == 422
    assert len(timeline(client, people, "owner", project_id)) == before


# ---------------------------------------------------------------------------
# Who can see the project timeline (PBAC activity:view)
# ---------------------------------------------------------------------------
def test_member_can_view_timeline(client, people, project_id):
    assert len(timeline(client, people, "member", project_id)) == 2


def test_outsider_cannot_view_timeline(client, people, project_id):
    response = client.get(f"/api/projects/{project_id}/activity", headers=h(people, "outsider"))
    assert response.status_code == 403
    assert response.json()["message"] == "Only project members can view this project's activity"


def test_timeline_of_missing_project_returns_404(client, people):
    assert client.get("/api/projects/9999/activity", headers=h(people, "owner")).status_code == 404


def test_timeline_requires_login(client, project_id):
    assert client.get(f"/api/projects/{project_id}/activity").status_code == 401
    assert client.get("/api/activity").status_code == 401


def test_timeline_has_no_write_endpoints(client, people, project_id):
    # An audit log is read-only: no way to add, change or remove entries
    url = f"/api/projects/{project_id}/activity"
    assert client.post(url, json={}, headers=h(people, "owner")).status_code == 405
    assert client.delete(url, headers=h(people, "owner")).status_code == 405


# ---------------------------------------------------------------------------
# My feed (GET /api/activity)
# ---------------------------------------------------------------------------
def test_outsider_feed_is_empty(client, people, project_id, task):
    assert feed(client, people, "outsider") == []


def test_new_member_sees_own_added_entry_but_not_earlier_history(client, people, project_id):
    # The member was added AFTER "project created", so only the "added" entry is theirs
    assert actions(feed(client, people, "member")) == ["member_added"]
    # ...but the project timeline (for current members) shows everything
    assert actions(timeline(client, people, "member", project_id)) == ["member_added", "project_created"]


def test_removed_member_sees_removal_but_nothing_after(client, people, project_id, task):
    client.delete(f"/api/projects/{project_id}/members/{uid(people, 'member')}", headers=h(people, "owner"))
    assert feed(client, people, "member")[0]["action"] == "member_removed"

    # Something happens later in the project -> the removed member must not see it
    client.post(f"/api/projects/{project_id}/tasks", json={"title": "Secret", "due_date": DUE}, headers=h(people, "owner"))
    assert "Secret" not in [item["target_name"] for item in feed(client, people, "member")]
    # And they lost access to the timeline itself
    assert client.get(f"/api/projects/{project_id}/activity", headers=h(people, "member")).status_code == 403


def test_deleted_project_stays_in_former_members_feed(client, people, project_id, task):
    assert client.delete(f"/api/projects/{project_id}", headers=h(people, "owner")).status_code == 200

    for who in ("owner", "member"):
        items = feed(client, people, who)
        assert items[0]["action"] == "project_deleted"
        assert items[0]["project_name"] == "Website"   # name copied, project row is gone
        assert items[0]["project_id"] is None          # link removed (SET NULL)
        assert items[0]["actor_name"] == "Owner"

    assert feed(client, people, "outsider") == []
    # The project timeline itself is gone with the project
    assert client.get(f"/api/projects/{project_id}/activity", headers=h(people, "owner")).status_code == 404


def test_feed_only_shows_my_projects(client, people, project_id):
    # The outsider creates their own project - the owner must not see it
    client.post("/api/projects", json={"name": "Private"}, headers=h(people, "outsider"))
    assert "Private" not in [item["project_name"] for item in feed(client, people, "owner")]
    assert [item["project_name"] for item in feed(client, people, "outsider")] == ["Private"]


def test_feed_pagination(client, people, project_id):
    for i in range(3):
        client.post(f"/api/projects/{project_id}/tasks", json={"title": f"Task {i}", "due_date": DUE},
                    headers=h(people, "owner"))
    # owner sees: project_created, member_added, 3 x task_created = 5
    response = client.get("/api/activity?page=2&limit=2", headers=h(people, "owner"))
    data = response.json()["data"]
    assert data["total"] == 5
    assert data["total_pages"] == 3
    assert len(data["items"]) == 2
    assert client.get("/api/activity?limit=101", headers=h(people, "owner")).status_code == 422
