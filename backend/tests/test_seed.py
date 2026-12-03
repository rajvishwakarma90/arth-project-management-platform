"""
Tests for the demo data script.
"""

from app.models import Project, Task, User
from app.seed import DEMO_PASSWORD, seed


def test_seed_creates_demo_data_once(db_session):
    assert seed(db_session) is True
    assert db_session.query(User).count() == 3
    assert db_session.query(Project).count() == 2
    assert db_session.query(Task).count() == 8

    # second run adds nothing
    assert seed(db_session) is False
    assert db_session.query(User).count() == 3


def test_demo_user_can_log_in_and_sees_data(client, db_session):
    seed(db_session)
    login = client.post("/api/auth/login", json={"email": "alice@demo.com", "password": DEMO_PASSWORD})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

    stats = client.get("/api/dashboard/stats", headers=headers).json()["data"]
    assert stats["total_projects"] == 1        # Alice is only in Website Redesign
    assert stats["total_tasks"] == 5
    assert stats["overdue_tasks"] == 1        # "Fix broken links"


def test_seed_writes_an_activity_history(client, db_session):
    seed(db_session)
    login = client.post("/api/auth/login", json={"email": "carol@demo.com", "password": DEMO_PASSWORD})
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

    feed = client.get("/api/activity?limit=100", headers=headers).json()["data"]
    actions = {item["action"] for item in feed["items"]}
    # Carol is in both projects, so she sees every kind of seeded event
    assert {"project_created", "member_added", "task_created", "task_status_changed"} <= actions
    assert feed["total"] == 2 + 3 + 8 + 2 + 2 * 2  # projects + members added + tasks + 2 in progress + 2 completed
