"""
API TESTS for tasks - CRUD, the 4 task PBAC rules, search/filter/pagination
and the email notifications each action creates.

Story:
  owner     created project "Website"
  member    is a member, creates tasks
  assignee  is a member, gets tasks assigned
  outsider  is NOT a member
"""

from datetime import date, timedelta

import pytest

from app.models import Notification

# Every new task needs a due date (required field) - one week from today.
DUE = (date.today() + timedelta(days=7)).isoformat()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture
def people(create_user):
    return {
        "owner": create_user(name="Owner", email="owner@test.com"),
        "member": create_user(name="Member", email="member@test.com"),
        "assignee": create_user(name="Assignee", email="assignee@test.com"),
        "outsider": create_user(name="Outsider", email="outsider@test.com"),
    }


def h(people, who):
    """headers of a person"""
    return people[who][1]


def uid(people, who):
    """user id of a person"""
    return people[who][0]


@pytest.fixture
def project_id(client, people):
    pid = client.post("/api/projects", json={"name": "Website"}, headers=h(people, "owner")).json()["data"]["id"]
    for who in ("member", "assignee"):
        client.post(f"/api/projects/{pid}/members", json={"email": f"{who}@test.com"}, headers=h(people, "owner"))
    return pid


@pytest.fixture
def task(client, people, project_id):
    """A task created by MEMBER and assigned to ASSIGNEE."""
    response = client.post(
        f"/api/projects/{project_id}/tasks",
        json={
            "title": "Build login page",
            "description": "Email and password form",
            "assignee_id": uid(people, "assignee"),
            "priority": "High",
            "due_date": DUE,
        },
        headers=h(people, "member"),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def emails_to(db_session, email, event=None):
    db_session.expire_all()
    query = db_session.query(Notification).filter(Notification.recipient_email == email)
    if event:
        query = query.filter(Notification.event_type == event)
    return query.all()


# ---------------------------------------------------------------------------
# Create  (PBAC: project members)
# ---------------------------------------------------------------------------
def test_member_creates_task_with_defaults(client, people, project_id):
    response = client.post(f"/api/projects/{project_id}/tasks", json={"title": "Write docs", "due_date": DUE}, headers=h(people, "member"))
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["status"] == "Todo"        # always starts as Todo
    assert data["priority"] == "Medium"    # default priority
    assert data["assignee"] is None
    assert data["creator"]["id"] == uid(people, "member")


def test_outsider_cannot_create_task(client, people, project_id):
    response = client.post(f"/api/projects/{project_id}/tasks", json={"title": "Hack", "due_date": DUE}, headers=h(people, "outsider"))
    assert response.status_code == 403


def test_assignee_must_be_project_member(client, people, project_id):
    response = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "Task", "assignee_id": uid(people, "outsider"), "due_date": DUE},
        headers=h(people, "member"),
    )
    assert response.status_code == 422
    assert response.json()["message"] == "Assignee must be a member of this project"


def test_due_date_cannot_be_in_past(client, people, project_id):
    yesterday = (date.today() - timedelta(days=2)).isoformat()
    response = client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "Task", "due_date": yesterday}, headers=h(people, "member")
    )
    assert response.status_code == 422


def test_due_date_is_required_on_create(client, people, project_id):
    response = client.post(f"/api/projects/{project_id}/tasks", json={"title": "No deadline"}, headers=h(people, "member"))
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "due_date"


def test_due_date_cannot_be_removed_on_update(client, people, task):
    response = client.put(f"/api/tasks/{task['id']}", json={"due_date": None}, headers=h(people, "member"))
    assert response.status_code == 422


def test_due_date_can_be_changed_on_update(client, people, task):
    new_due = (date.today() + timedelta(days=14)).isoformat()
    response = client.put(f"/api/tasks/{task['id']}", json={"due_date": new_due}, headers=h(people, "member"))
    assert response.status_code == 200
    assert response.json()["data"]["due_date"] == new_due


def test_create_task_validation(client, people, project_id):
    url = f"/api/projects/{project_id}/tasks"
    assert client.post(url, json={}, headers=h(people, "member")).status_code == 422
    assert client.post(url, json={"title": "Task", "priority": "Urgent", "due_date": DUE}, headers=h(people, "member")).status_code == 422


def test_create_task_in_missing_project_returns_404(client, people):
    assert client.post("/api/projects/9999/tasks", json={"title": "Task", "due_date": DUE}, headers=h(people, "member")).status_code == 404


def test_create_task_emails_assignee_and_owner(client, db_session, people, task):
    assert len(emails_to(db_session, "assignee@test.com", "task_created")) == 1
    assert len(emails_to(db_session, "owner@test.com", "task_created")) == 1
    assert emails_to(db_session, "member@test.com", "task_created") == []  # creator not emailed about own action
    # every task notification remembers its project (for the "Open project" link)
    assert emails_to(db_session, "owner@test.com", "task_created")[0].project_id == task["project_id"]


# ---------------------------------------------------------------------------
# View
# ---------------------------------------------------------------------------
def test_member_can_view_task_with_permissions(client, people, task):
    response = client.get(f"/api/tasks/{task['id']}", headers=h(people, "assignee"))
    assert response.status_code == 200
    permissions = response.json()["data"]["permissions"]
    assert permissions == {"can_update": True, "can_delete": False, "can_complete": True}


def test_outsider_cannot_view_task(client, people, task):
    assert client.get(f"/api/tasks/{task['id']}", headers=h(people, "outsider")).status_code == 403


def test_view_missing_task_returns_404(client, people):
    assert client.get("/api/tasks/9999", headers=h(people, "member")).status_code == 404


# ---------------------------------------------------------------------------
# Update  (PBAC: creator OR assignee)
# ---------------------------------------------------------------------------
def test_creator_can_update_task(client, people, task):
    response = client.put(f"/api/tasks/{task['id']}", json={"title": "Build login v2"}, headers=h(people, "member"))
    assert response.status_code == 200
    assert response.json()["data"]["title"] == "Build login v2"
    assert response.json()["data"]["priority"] == "High"  # unchanged


def test_assignee_can_update_task(client, people, task):
    response = client.put(f"/api/tasks/{task['id']}", json={"priority": "Low"}, headers=h(people, "assignee"))
    assert response.status_code == 200


def test_owner_who_is_not_creator_or_assignee_cannot_update(client, people, task):
    response = client.put(f"/api/tasks/{task['id']}", json={"title": "Owner edit"}, headers=h(people, "owner"))
    assert response.status_code == 403


def test_unassign_with_null(client, people, task):
    response = client.put(f"/api/tasks/{task['id']}", json={"assignee_id": None}, headers=h(people, "member"))
    assert response.status_code == 200
    assert response.json()["data"]["assignee"] is None


def test_update_title_to_null_returns_422(client, people, task):
    response = client.put(f"/api/tasks/{task['id']}", json={"title": None}, headers=h(people, "member"))
    assert response.status_code == 422


def test_reassign_emails_new_assignee(client, db_session, people, task):
    client.put(f"/api/tasks/{task['id']}", json={"assignee_id": uid(people, "owner")}, headers=h(people, "member"))
    assert len(emails_to(db_session, "owner@test.com", "task_assigned")) == 1


# ---------------------------------------------------------------------------
# Status + completion rule
# ---------------------------------------------------------------------------
def test_assignee_moves_task_to_in_progress(client, db_session, people, task):
    response = client.patch(f"/api/tasks/{task['id']}/status", json={"status": "In Progress"}, headers=h(people, "assignee"))
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "In Progress"
    # creator + owner notified, with the change in the body
    sent = emails_to(db_session, "member@test.com", "task_status_changed")
    assert len(sent) == 1
    assert "status: Todo -> In Progress" in sent[0].body
    assert len(emails_to(db_session, "owner@test.com", "task_status_changed")) == 1


def test_complete_task_with_full_info(client, db_session, people, task):
    response = client.patch(f"/api/tasks/{task['id']}/status", json={"status": "Completed"}, headers=h(people, "assignee"))
    assert response.status_code == 200
    assert len(emails_to(db_session, "owner@test.com", "task_completed")) == 1


def test_cannot_complete_task_without_assignee(client, people, project_id):
    created = client.post(
        f"/api/projects/{project_id}/tasks", json={"title": "No one", "description": "x", "due_date": DUE}, headers=h(people, "member")
    ).json()["data"]
    response = client.patch(f"/api/tasks/{created['id']}/status", json={"status": "Completed"}, headers=h(people, "member"))
    assert response.status_code == 422
    assert "assignee" in response.json()["message"]


def test_cannot_complete_task_without_description(client, people, project_id):
    created = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "No description", "assignee_id": uid(people, "assignee"), "due_date": DUE},
        headers=h(people, "member"),
    ).json()["data"]
    response = client.patch(f"/api/tasks/{created['id']}/status", json={"status": "Completed"}, headers=h(people, "member"))
    assert response.status_code == 422
    assert "description" in response.json()["message"]


def test_can_add_description_and_complete_in_one_request(client, people, project_id):
    created = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "Fix bug", "assignee_id": uid(people, "assignee"), "due_date": DUE},
        headers=h(people, "member"),
    ).json()["data"]
    response = client.put(
        f"/api/tasks/{created['id']}",
        json={"description": "Fixed null check", "status": "Completed"},
        headers=h(people, "assignee"),
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "Completed"


def test_outsider_cannot_change_status(client, people, task):
    response = client.patch(f"/api/tasks/{task['id']}/status", json={"status": "Completed"}, headers=h(people, "outsider"))
    assert response.status_code == 403


def test_invalid_status_value_returns_422(client, people, task):
    response = client.patch(f"/api/tasks/{task['id']}/status", json={"status": "Done"}, headers=h(people, "assignee"))
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Delete  (PBAC: project owner AND status Todo)
# ---------------------------------------------------------------------------
def test_owner_can_delete_todo_task(client, db_session, people, task):
    response = client.delete(f"/api/tasks/{task['id']}", headers=h(people, "owner"))
    assert response.status_code == 200
    assert client.get(f"/api/tasks/{task['id']}", headers=h(people, "owner")).status_code == 404
    # creator + assignee get a "deleted" email
    assert len(emails_to(db_session, "member@test.com", "task_deleted")) == 1
    assert len(emails_to(db_session, "assignee@test.com", "task_deleted")) == 1


def test_owner_cannot_delete_in_progress_task(client, people, task):
    client.patch(f"/api/tasks/{task['id']}/status", json={"status": "In Progress"}, headers=h(people, "assignee"))
    response = client.delete(f"/api/tasks/{task['id']}", headers=h(people, "owner"))
    assert response.status_code == 403
    assert response.json()["message"] == "Only tasks with status 'Todo' can be deleted"


def test_creator_who_is_not_owner_cannot_delete(client, people, task):
    assert client.delete(f"/api/tasks/{task['id']}", headers=h(people, "member")).status_code == 403


# ---------------------------------------------------------------------------
# List: search, filters, sorting, pagination
# ---------------------------------------------------------------------------
@pytest.fixture
def many_tasks(client, people, project_id):
    specs = [
        ("Design homepage", "High", None),
        ("Write API docs", "Low", "assignee"),
        ("Homepage SEO", "Medium", "assignee"),
        ("Deploy server", "High", None),
    ]
    for title, priority, who in specs:
        body = {"title": title, "priority": priority, "description": "details", "due_date": DUE}
        if who:
            body["assignee_id"] = uid(people, who)
        client.post(f"/api/projects/{project_id}/tasks", json=body, headers=h(people, "member"))


def test_search_title_case_insensitive(client, people, many_tasks):
    data = client.get("/api/tasks?search=HOMEPAGE", headers=h(people, "member")).json()["data"]
    assert data["total"] == 2


def test_filter_by_priority_and_status(client, people, many_tasks):
    data = client.get("/api/tasks?priority=High&status=Todo", headers=h(people, "member")).json()["data"]
    assert data["total"] == 2
    assert all(t["priority"] == "High" for t in data["items"])


def test_assigned_to_me(client, people, many_tasks):
    data = client.get("/api/tasks?assigned_to_me=true", headers=h(people, "assignee")).json()["data"]
    assert data["total"] == 2


def test_pagination(client, people, many_tasks):
    data = client.get("/api/tasks?page=2&limit=3", headers=h(people, "member")).json()["data"]
    assert data["total"] == 4
    assert data["total_pages"] == 2
    assert len(data["items"]) == 1


def test_sort_by_title_ascending(client, people, many_tasks):
    items = client.get("/api/tasks?sort_by=title&order=asc", headers=h(people, "member")).json()["data"]["items"]
    titles = [t["title"] for t in items]
    assert titles == sorted(titles)


def test_sort_by_priority_uses_meaning_not_alphabet(client, people, many_tasks):
    items = client.get("/api/tasks?sort_by=priority&order=desc", headers=h(people, "member")).json()["data"]["items"]
    assert [t["priority"] for t in items] == ["High", "High", "Medium", "Low"]


def test_outsider_sees_no_tasks(client, people, many_tasks):
    assert client.get("/api/tasks", headers=h(people, "outsider")).json()["data"]["total"] == 0


def test_project_tasks_endpoint_and_pbac(client, people, project_id, many_tasks):
    assert client.get(f"/api/projects/{project_id}/tasks", headers=h(people, "member")).json()["data"]["total"] == 4
    assert client.get(f"/api/projects/{project_id}/tasks", headers=h(people, "outsider")).status_code == 403


def test_invalid_filter_values_return_422(client, people):
    assert client.get("/api/tasks?status=Done", headers=h(people, "member")).status_code == 422
    assert client.get("/api/tasks?sort_by=password", headers=h(people, "member")).status_code == 422
    assert client.get("/api/tasks?limit=1000", headers=h(people, "member")).status_code == 422
