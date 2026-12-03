"""
DEMO DATA - fills the database with example users, projects and tasks so a
reviewer can log in and see a working app immediately.

Run:
    python -m app.seed                               (local)
    docker compose exec backend python -m app.seed   (Docker)

Safe to run twice: if the demo users already exist, nothing is added.

Demo logins (password for all: Password123):
    alice@demo.com  - owns "Website Redesign"
    bob@demo.com    - owns "Mobile App", member of Website Redesign
    carol@demo.com  - member of both
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import ActivityAction, Project, ProjectMember, Task, TaskPriority, TaskStatus, User
from app.services.activity_service import log_activity

DEMO_PASSWORD = "Password123"


def seed(db: Session) -> bool:
    """Insert demo data. Returns False if it was already there."""
    if db.scalar(select(User).where(User.email == "alice@demo.com")):
        return False

    password_hash = hash_password(DEMO_PASSWORD)  # hash once, reuse (bcrypt is slow on purpose)
    alice = User(name="Alice Sharma", email="alice@demo.com", password_hash=password_hash)
    bob = User(name="Bob Mehta", email="bob@demo.com", password_hash=password_hash)
    carol = User(name="Carol Iyer", email="carol@demo.com", password_hash=password_hash)
    db.add_all([alice, bob, carol])
    db.flush()

    website = Project(name="Website Redesign", description="New marketing site with blog and pricing page", owner_id=alice.id)
    website.members = [ProjectMember(user_id=u.id) for u in (alice, bob, carol)]
    mobile = Project(name="Mobile App", description="First version of the Android and iOS app", owner_id=bob.id)
    mobile.members = [ProjectMember(user_id=u.id) for u in (bob, carol)]
    db.add_all([website, mobile])
    db.flush()

    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    def task(project, title, description, creator, assignee, status, priority, due_in_days):
        return Task(
            project_id=project.id, title=title, description=description,
            created_by=creator.id, assignee_id=assignee.id if assignee else None,
            status=status, priority=priority,
            due_date=today + timedelta(days=due_in_days) if due_in_days is not None else None,
        )

    tasks = [
        task(website, "Design new homepage", "Hero section, features grid and footer", alice, carol,
             TaskStatus.COMPLETED, TaskPriority.HIGH, -3),
        task(website, "Build pricing page", "Three plans with monthly / yearly toggle", alice, bob,
             TaskStatus.IN_PROGRESS, TaskPriority.HIGH, 4),
        task(website, "Write launch blog post", "", bob, carol,
             TaskStatus.TODO, TaskPriority.MEDIUM, 10),
        task(website, "Set up analytics", "Page views and sign-up funnel", alice, None,
             TaskStatus.TODO, TaskPriority.LOW, 7),
        task(website, "Fix broken links", "Old /docs links return 404", carol, carol,
             TaskStatus.TODO, TaskPriority.MEDIUM, -1),  # overdue
        task(mobile, "Login screen", "Email + password with validation", bob, carol,
             TaskStatus.IN_PROGRESS, TaskPriority.HIGH, 2),
        task(mobile, "Push notifications", "Firebase setup for Android and iOS", bob, bob,
             TaskStatus.TODO, TaskPriority.MEDIUM, 14),
        task(mobile, "App icon", "Final icon in all required sizes", carol, carol,
             TaskStatus.COMPLETED, TaskPriority.LOW, -5),
    ]
    db.add_all(tasks)
    db.flush()

    _write_history(db, [website, mobile], tasks, {u.id: u for u in (alice, bob, carol)})
    db.commit()
    return True


def _write_history(db: Session, projects: list[Project], tasks: list[Task], users: dict[int, User]) -> None:
    """Fill the activity timeline the same way real actions would have."""
    for project in projects:
        owner = users[project.owner_id]
        log_activity(db, ActivityAction.PROJECT_CREATED, actor=owner, project=project)
        for member in project.members:
            if member.user_id != owner.id:
                log_activity(db, ActivityAction.MEMBER_ADDED, actor=owner, project=project,
                             target_name=users[member.user_id].name)

    for t in tasks:
        project = next(p for p in projects if p.id == t.project_id)
        creator = users[t.created_by]
        assignee = users.get(t.assignee_id)
        log_activity(db, ActivityAction.TASK_CREATED, actor=creator, project=project, task=t,
                     target_name=t.title, details=assignee.name if assignee else None)
        # Tasks that are already further along: record how they got there
        mover = assignee or creator
        if t.status in (TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED):
            log_activity(db, ActivityAction.TASK_STATUS_CHANGED, actor=mover, project=project, task=t,
                         target_name=t.title, details="Todo -> In Progress")
        if t.status == TaskStatus.COMPLETED:
            log_activity(db, ActivityAction.TASK_STATUS_CHANGED, actor=mover, project=project, task=t,
                         target_name=t.title, details="In Progress -> Completed")


if __name__ == "__main__":
    from app.database.connection import SessionLocal

    with SessionLocal() as session:
        if seed(session):
            print("Demo data created. Log in as alice@demo.com / bob@demo.com / carol@demo.com "
                  f"with password {DEMO_PASSWORD}")
        else:
            print("Demo data already exists - nothing to do.")
