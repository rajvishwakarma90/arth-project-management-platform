"""
Tests for EMAIL NOTIFICATIONS.

We never talk to a real mail server in tests. Instead we "monkeypatch"
(temporarily replace) send_email with a fake function that just records
what WOULD have been sent. After the test, pytest puts the real one back.
"""

import pytest

from app.core.config import settings
from app.models import Notification, Project, ProjectMember, Task, TaskStatus, User
from app.services.notification_service import TaskEvent, deliver_notifications, notify_task_event


# ---------------------------------------------------------------------------
# Test data: owner creates a project, member creates a task assigned to assignee
# ---------------------------------------------------------------------------
@pytest.fixture
def world(db_session):
    owner = User(name="Owner", email="owner@test.com", password_hash="x")
    member = User(name="Member", email="member@test.com", password_hash="x")
    assignee = User(name="Assignee", email="assignee@test.com", password_hash="x")
    db_session.add_all([owner, member, assignee])
    db_session.flush()

    project = Project(name="Website", owner_id=owner.id)
    project.members = [ProjectMember(user_id=u.id) for u in (owner, member, assignee)]
    db_session.add(project)
    db_session.flush()

    task = Task(
        project_id=project.id, title="Build login page", description="Email + password form",
        created_by=member.id, assignee_id=assignee.id, status=TaskStatus.TODO,
    )
    db_session.add(task)
    db_session.commit()
    return {"owner": owner, "member": member, "assignee": assignee, "project": project, "task": task}


@pytest.fixture
def sent_emails(monkeypatch):
    """Turn emails ON and replace the real sender with a recorder."""
    sent = []
    monkeypatch.setattr(settings, "EMAIL_ENABLED", True)
    monkeypatch.setattr("app.core.email.send_email", lambda to, subject, body: sent.append((to, subject, body)))
    return sent


def recipients_of(db_session, ids):
    rows = db_session.query(Notification).filter(Notification.id.in_(ids)).all()
    return sorted(n.recipient_email for n in rows)


# ---------------------------------------------------------------------------
# Who receives which email
# ---------------------------------------------------------------------------
def test_assigned_event_goes_only_to_assignee(db_session, world):
    ids = notify_task_event(db_session, TaskEvent.ASSIGNED, world["task"], actor=world["member"])
    assert recipients_of(db_session, ids) == ["assignee@test.com"]


def test_status_change_goes_to_creator_assignee_owner_but_not_actor(db_session, world):
    ids = notify_task_event(
        db_session, TaskEvent.STATUS_CHANGED, world["task"], actor=world["assignee"],
        changes={"status": (TaskStatus.TODO, TaskStatus.IN_PROGRESS)},
    )
    # assignee did it -> not emailed about their own action
    assert recipients_of(db_session, ids) == ["member@test.com", "owner@test.com"]


def test_no_duplicate_email_when_owner_is_also_creator(db_session, world):
    world["task"].created_by = world["owner"].id
    db_session.commit()
    db_session.refresh(world["task"])
    ids = notify_task_event(db_session, TaskEvent.UPDATED, world["task"], actor=world["assignee"])
    assert recipients_of(db_session, ids) == ["owner@test.com"]  # only once


def test_unassigned_task_does_not_crash(db_session, world):
    world["task"].assignee_id = None
    db_session.commit()
    db_session.refresh(world["task"])
    ids = notify_task_event(db_session, TaskEvent.CREATED, world["task"], actor=world["member"])
    assert recipients_of(db_session, ids) == ["owner@test.com"]


def test_email_body_contains_task_details_and_changes(db_session, world):
    ids = notify_task_event(
        db_session, TaskEvent.STATUS_CHANGED, world["task"], actor=world["assignee"],
        changes={"status": (TaskStatus.TODO, TaskStatus.IN_PROGRESS)},
    )
    notification = db_session.get(Notification, ids[0])
    assert notification.subject == "[ARTH PM] Task status changed: Build login page"
    assert "Assignee changed the status" in notification.body
    assert "status: Todo -> In Progress" in notification.body
    assert notification.status == "pending"


# ---------------------------------------------------------------------------
# Delivery
# ---------------------------------------------------------------------------
def test_deliver_sends_email_and_marks_sent(db_session, db_engine, world, sent_emails):
    ids = notify_task_event(db_session, TaskEvent.ASSIGNED, world["task"], actor=world["member"])
    db_session.commit()

    deliver_notifications(db_engine, ids)

    assert sent_emails[0][0] == "assignee@test.com"
    db_session.expire_all()
    notification = db_session.get(Notification, ids[0])
    assert notification.status == "sent"
    assert notification.sent_at is not None


def test_failed_email_is_recorded_and_does_not_crash(db_session, db_engine, world, monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_ENABLED", True)

    def broken_sender(to, subject, body):
        raise ConnectionRefusedError("SMTP server is down")

    monkeypatch.setattr("app.core.email.send_email", broken_sender)
    ids = notify_task_event(db_session, TaskEvent.ASSIGNED, world["task"], actor=world["member"])
    db_session.commit()

    deliver_notifications(db_engine, ids)  # must NOT raise

    db_session.expire_all()
    notification = db_session.get(Notification, ids[0])
    assert notification.status == "failed"
    assert "SMTP server is down" in notification.error


def test_disabled_email_marks_skipped(db_session, db_engine, world, monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_ENABLED", False)
    ids = notify_task_event(db_session, TaskEvent.ASSIGNED, world["task"], actor=world["member"])
    db_session.commit()

    deliver_notifications(db_engine, ids)

    db_session.expire_all()
    assert db_session.get(Notification, ids[0]).status == "skipped"


# ---------------------------------------------------------------------------
# API: GET /api/notifications
# ---------------------------------------------------------------------------
def test_user_sees_only_own_notifications(client, db_session, create_user):
    alice_id, alice_headers = create_user(name="Alice", email="alice@test.com")
    _, bob_headers = create_user(name="Bob", email="bob@test.com")
    db_session.add(Notification(
        user_id=alice_id, event_type="task_assigned", recipient_email="alice@test.com",
        subject="Task assigned to you", body="...", status="sent",
    ))
    db_session.commit()

    alice = client.get("/api/notifications", headers=alice_headers).json()["data"]
    bob = client.get("/api/notifications", headers=bob_headers).json()["data"]
    assert alice["total"] == 1
    assert alice["items"][0]["subject"] == "Task assigned to you"
    assert bob["total"] == 0


def test_notifications_require_login(client):
    assert client.get("/api/notifications").status_code == 401


# ---------------------------------------------------------------------------
# API: read / unread (the red badge)
# ---------------------------------------------------------------------------
@pytest.fixture
def inbox(client, db_session, create_user):
    """Alice has 3 unread notifications, Bob has none."""
    alice_id, alice_headers = create_user(name="Alice", email="alice@test.com")
    _, bob_headers = create_user(name="Bob", email="bob@test.com")
    rows = [
        Notification(user_id=alice_id, event_type="task_assigned", recipient_email="alice@test.com",
                     subject=f"Task {i}", body="...", status="sent")
        for i in range(3)
    ]
    db_session.add_all(rows)
    db_session.commit()
    return {"alice": alice_headers, "bob": bob_headers, "ids": [r.id for r in rows]}


def unread(client, headers):
    return client.get("/api/notifications/unread-count", headers=headers).json()["data"]["unread"]


def test_new_notifications_are_unread(client, inbox):
    assert unread(client, inbox["alice"]) == 3
    assert unread(client, inbox["bob"]) == 0
    items = client.get("/api/notifications", headers=inbox["alice"]).json()["data"]["items"]
    assert all(n["is_read"] is False and n["read_at"] is None for n in items)


def test_mark_one_as_read(client, inbox):
    response = client.patch(f"/api/notifications/{inbox['ids'][0]}/read", headers=inbox["alice"])
    assert response.status_code == 200
    assert response.json()["data"]["is_read"] is True
    assert unread(client, inbox["alice"]) == 2


def test_mark_as_read_twice_keeps_first_time(client, inbox):
    first = client.patch(f"/api/notifications/{inbox['ids'][0]}/read", headers=inbox["alice"]).json()["data"]
    second = client.patch(f"/api/notifications/{inbox['ids'][0]}/read", headers=inbox["alice"]).json()["data"]
    assert first["read_at"] == second["read_at"]


def test_cannot_mark_someone_elses_notification(client, inbox):
    response = client.patch(f"/api/notifications/{inbox['ids'][0]}/read", headers=inbox["bob"])
    assert response.status_code == 404           # not even revealed that it exists
    assert unread(client, inbox["alice"]) == 3   # Alice's stays unread


def test_mark_missing_notification_returns_404(client, inbox):
    assert client.patch("/api/notifications/9999/read", headers=inbox["alice"]).status_code == 404


def test_mark_all_as_read_only_touches_my_notifications(client, db_session, inbox):
    # Bob gets one too, to prove "read-all" by Alice doesn't touch it
    bob_id = client.get("/api/auth/me", headers=inbox["bob"]).json()["data"]["id"]
    db_session.add(Notification(user_id=bob_id, event_type="task_assigned", recipient_email="bob@test.com",
                                subject="Bob's", body="...", status="sent"))
    db_session.commit()

    response = client.patch("/api/notifications/read-all", headers=inbox["alice"])
    assert response.status_code == 200
    assert response.json()["message"] == "3 notification(s) marked as read"
    assert unread(client, inbox["alice"]) == 0
    assert unread(client, inbox["bob"]) == 1


def test_unread_endpoints_require_login(client):
    assert client.get("/api/notifications/unread-count").status_code == 401
    assert client.patch("/api/notifications/read-all").status_code == 401
    assert client.patch("/api/notifications/1/read").status_code == 401
