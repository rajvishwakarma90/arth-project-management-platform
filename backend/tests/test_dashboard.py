"""
API TESTS for GET /api/dashboard/stats
"""

from datetime import datetime, timedelta, timezone

from app.models import Task, TaskStatus


def test_dashboard_requires_login(client):
    assert client.get("/api/dashboard/stats").status_code == 401


def test_dashboard_empty_for_new_user(client, create_user):
    _, headers = create_user()
    data = client.get("/api/dashboard/stats", headers=headers).json()["data"]
    assert data["total_projects"] == 0
    assert data["total_tasks"] == 0
    assert data["completion_rate"] == 0.0


def test_dashboard_counts(client, db_session, create_user):
    owner_id, owner = create_user(name="Owner", email="owner@test.com")
    _, other = create_user(name="Other", email="other@test.com")

    # Project A: 1 Todo (overdue, assigned to me) + 1 Completed  -> active
    # Project B: 1 Completed only                                 -> NOT active
    # Project C: no tasks                                         -> NOT active
    a = client.post("/api/projects", json={"name": "Project A"}, headers=owner).json()["data"]["id"]
    b = client.post("/api/projects", json={"name": "Project B"}, headers=owner).json()["data"]["id"]
    client.post("/api/projects", json={"name": "Project C"}, headers=owner)
    # someone else's project must NOT be counted
    client.post("/api/projects", json={"name": "Not mine"}, headers=other)

    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.add_all([
        Task(project_id=a, title="Overdue", created_by=owner_id, assignee_id=owner_id,
             status=TaskStatus.TODO, due_date=yesterday),
        Task(project_id=a, title="Done A", created_by=owner_id, status=TaskStatus.COMPLETED),
        Task(project_id=b, title="Done B", created_by=owner_id, status=TaskStatus.COMPLETED),
    ])
    db_session.commit()

    data = client.get("/api/dashboard/stats", headers=owner).json()["data"]
    assert data["total_projects"] == 3
    assert data["owned_projects"] == 3
    assert data["active_projects"] == 1
    assert data["total_tasks"] == 3
    assert data["completed_tasks"] == 2
    assert data["pending_tasks"] == 1
    assert data["my_open_tasks"] == 1
    assert data["overdue_tasks"] == 1
    assert data["completion_rate"] == 66.7
    assert data["tasks_by_status"] == {"todo": 1, "in_progress": 0, "completed": 2}
    assert data["tasks_by_priority"]["medium"] == 3
