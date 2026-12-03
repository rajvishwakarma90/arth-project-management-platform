"""
TESTS for the "deadline approaching" reminder job (reminder_service).

We call send_due_soon_reminders(engine, today=...) directly - the background
timer is switched off in tests (conftest.py) so nothing runs on its own.

Story:
  owner     owns project "Website"
  member    creates the tasks
  assignee  has to do them
"""

from datetime import datetime, timedelta, timezone

import pytest

from app.models import Notification, Task
from app.services.reminder_service import send_due_soon_reminders

TODAY = datetime.now(timezone.utc).date()  # the API uses the UTC date too


@pytest.fixture
def people(create_user):
    return {
        "owner": create_user(name="Owner", email="owner@test.com"),
        "member": create_user(name="Member", email="member@test.com"),
        "assignee": create_user(name="Assignee", email="assignee@test.com"),
    }


@pytest.fixture
def project_id(client, people):
    headers = people["owner"][1]
    pid = client.post("/api/projects", json={"name": "Website"}, headers=headers).json()["data"]["id"]
    for who in ("member", "assignee"):
        client.post(f"/api/projects/{pid}/members", json={"email": f"{who}@test.com"}, headers=headers)
    return pid


@pytest.fixture
def make_task(client, people, project_id):
    """Create a task (by MEMBER) due in `days` days, assigned to ASSIGNEE by default."""

    def _make(days: int, assignee: str | None = "assignee", title: str = "Build login page"):
        body = {"title": title, "description": "details", "due_date": (TODAY + timedelta(days=days)).isoformat()}
        if assignee:
            body["assignee_id"] = people[assignee][0]
        response = client.post(f"/api/projects/{project_id}/tasks", json=body, headers=people["member"][1])
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return _make


def reminders(db_session, email=None):
    db_session.expire_all()
    query = db_session.query(Notification).filter(Notification.event_type == "task_due_soon")
    if email:
        query = query.filter(Notification.recipient_email == email)
    return query.all()


def test_task_due_tomorrow_reminds_assignee_and_creator(db_engine, db_session, make_task):
    task = make_task(days=1)
    assert send_due_soon_reminders(db_engine, today=TODAY) == 2

    to_assignee = reminders(db_session, "assignee@test.com")
    assert len(to_assignee) == 1
    assert to_assignee[0].subject == "[ARTH PM] Deadline approaching: Build login page"
    assert "is due soon" in to_assignee[0].body
    assert to_assignee[0].task_id == task["id"]
    assert to_assignee[0].project_id == task["project_id"]
    assert len(reminders(db_session, "member@test.com")) == 1   # creator
    assert reminders(db_session, "owner@test.com") == []         # owner is not involved in the task


def test_task_due_today_is_reminded(db_engine, db_session, make_task):
    make_task(days=0)
    assert send_due_soon_reminders(db_engine, today=TODAY) == 2


def test_second_run_sends_no_duplicate(db_engine, db_session, make_task):
    make_task(days=1)
    send_due_soon_reminders(db_engine, today=TODAY)
    assert send_due_soon_reminders(db_engine, today=TODAY) == 0  # already reminded for this date
    assert len(reminders(db_session)) == 2


def test_moving_the_due_date_gives_a_new_reminder(client, db_engine, db_session, people, make_task):
    task = make_task(days=1)
    send_due_soon_reminders(db_engine, today=TODAY)

    new_due = (TODAY + timedelta(days=5)).isoformat()
    client.put(f"/api/tasks/{task['id']}", json={"due_date": new_due}, headers=people["member"][1])
    assert send_due_soon_reminders(db_engine, today=TODAY) == 0                       # 5 days away: not yet
    assert send_due_soon_reminders(db_engine, today=TODAY + timedelta(days=4)) == 2  # the day before: again


def test_task_due_later_is_not_reminded(db_engine, db_session, make_task):
    make_task(days=3)
    assert send_due_soon_reminders(db_engine, today=TODAY) == 0


def test_overdue_task_is_not_reminded(db_engine, db_session, make_task):
    make_task(days=1)
    # pretend it is 3 days later -> the deadline has passed, it's overdue, not "approaching"
    assert send_due_soon_reminders(db_engine, today=TODAY + timedelta(days=3)) == 0


def test_completed_task_is_not_reminded(client, db_engine, db_session, people, make_task):
    task = make_task(days=1)
    response = client.patch(f"/api/tasks/{task['id']}/status", json={"status": "Completed"}, headers=people["assignee"][1])
    assert response.status_code == 200
    assert send_due_soon_reminders(db_engine, today=TODAY) == 0


def test_unassigned_task_reminds_only_the_creator(db_engine, db_session, make_task):
    make_task(days=1, assignee=None)
    assert send_due_soon_reminders(db_engine, today=TODAY) == 1
    assert len(reminders(db_session, "member@test.com")) == 1


def test_creator_who_is_also_assignee_gets_one_email(db_engine, db_session, make_task):
    make_task(days=1, assignee="member")
    assert send_due_soon_reminders(db_engine, today=TODAY) == 1


def test_reminder_is_marked_on_the_task(db_engine, db_session, make_task):
    task = make_task(days=1)
    send_due_soon_reminders(db_engine, today=TODAY)
    db_session.expire_all()
    saved = db_session.get(Task, task["id"])
    assert saved.due_reminder_sent_for == saved.due_date


def test_reminder_shows_in_app_notifications(client, db_engine, people, make_task):
    make_task(days=1)
    send_due_soon_reminders(db_engine, today=TODAY)
    items = client.get("/api/notifications", headers=people["assignee"][1]).json()["data"]["items"]
    assert "task_due_soon" in [n["event_type"] for n in items]
