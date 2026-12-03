"""
EMAIL NOTIFICATIONS for task events (and "you were added to a project").

THE FLOW (2 phases, so the API stays fast):

  Phase 1 - inside the request (fast, no network):
      task_service changes a task
        -> notify_task_event(...)        decides WHO gets an email and
                                         saves "pending" rows in notifications
  Phase 2 - after the response is sent (FastAPI BackgroundTasks):
      deliver_notifications(...)         actually talks to the SMTP server
                                         and marks each row sent / failed

So the user never waits for the mail server, and if the mail server is
down the API still works - the notification is just marked "failed".

WHO GETS WHAT
-------------
  event            recipients
  ---------------  --------------------------------------
  task_created     assignee + project owner
  task_assigned    the new assignee
  task_updated     creator + assignee + project owner
  status_changed   creator + assignee + project owner
  task_completed   creator + assignee + project owner
  task_deleted     creator + assignee
  member_added     the person who was added to the project
  task_due_soon    assignee + creator   (sent by the system, see reminder_service)
The person who DID the action is never emailed about their own action.
"""

import logging
import math
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Engine, func, select, update
from sqlalchemy.orm import Session

from app.core import email as email_sender
from app.core.exceptions import NotFoundError
from app.core.config import settings
from app.models import Notification, Project, Task, User
from app.schemas.common import PaginatedData
from app.schemas.notification import NotificationResponse

logger = logging.getLogger(__name__)


class TaskEvent(str, Enum):
    CREATED = "task_created"
    ASSIGNED = "task_assigned"
    UPDATED = "task_updated"
    STATUS_CHANGED = "task_status_changed"
    COMPLETED = "task_completed"
    DELETED = "task_deleted"
    DUE_SOON = "task_due_soon"  # "deadline approaching" reminder (no actor)


# Subject line for each event ({title} is filled in later)
SUBJECTS = {
    TaskEvent.CREATED: "New task in {project}: {title}",
    TaskEvent.ASSIGNED: "Task assigned to you: {title}",
    TaskEvent.UPDATED: "Task updated: {title}",
    TaskEvent.STATUS_CHANGED: "Task status changed: {title}",
    TaskEvent.COMPLETED: "Task completed: {title}",
    TaskEvent.DELETED: "Task deleted: {title}",
    TaskEvent.DUE_SOON: "Deadline approaching: {title}",
}

# First sentence of the email body for each event
INTROS = {
    TaskEvent.CREATED: "{actor} created a new task in project \"{project}\".",
    TaskEvent.ASSIGNED: "{actor} assigned a task to you in project \"{project}\".",
    TaskEvent.UPDATED: "{actor} updated a task in project \"{project}\".",
    TaskEvent.STATUS_CHANGED: "{actor} changed the status of a task in project \"{project}\".",
    TaskEvent.COMPLETED: "{actor} marked a task as Completed in project \"{project}\".",
    TaskEvent.DELETED: "{actor} deleted a task from project \"{project}\".",
    TaskEvent.DUE_SOON: "Reminder: a task in project \"{project}\" is due soon and is not completed yet.",
}


# ---------------------------------------------------------------------------
# Phase 1 - decide recipients and save "pending" notifications
# ---------------------------------------------------------------------------
def _recipients(event: TaskEvent, task: Task, actor: User | None, exclude_user_ids: set[int]) -> list[User]:
    owner = task.project.owner
    if event == TaskEvent.ASSIGNED:
        candidates = [task.assignee]
    elif event == TaskEvent.DUE_SOON:
        candidates = [task.assignee, task.creator]  # the people who must finish it
    elif event == TaskEvent.CREATED:
        candidates = [task.assignee, owner]
    elif event == TaskEvent.DELETED:
        candidates = [task.creator, task.assignee]
    else:
        candidates = [task.creator, task.assignee, owner]

    # Remove: empty values (no assignee), the actor, and duplicates
    # (e.g. creator and owner are often the same person).
    # actor is None for system events (reminders) -> nobody is skipped.
    unique: dict[int, User] = {}
    for user in candidates:
        is_actor = actor is not None and user is not None and user.id == actor.id
        if user is not None and not is_actor and user.id not in exclude_user_ids:
            unique[user.id] = user
    return list(unique.values())


def _value(enum_or_text) -> str:
    """TaskStatus.IN_PROGRESS -> 'In Progress'; plain text stays as it is."""
    return getattr(enum_or_text, "value", enum_or_text)


def _build_body(event: TaskEvent, task: Task, actor: User | None, recipient: User, changes: dict | None) -> str:
    lines = [
        f"Hi {recipient.name},",
        "",
        INTROS[event].format(actor=actor.name if actor else "ARTH PM", project=task.project.name),
        "",
        f"Task:      {task.title}",
        f"Status:    {_value(task.status)}",
        f"Priority:  {_value(task.priority)}",
        f"Assignee:  {task.assignee.name if task.assignee else 'Unassigned'}",
        f"Due date:  {task.due_date.date().isoformat() if task.due_date else 'Not set'}",
    ]
    if changes:
        lines += ["", "What changed:"]
        for field, (old, new) in changes.items():
            lines.append(f"  - {field}: {_value(old) or '-'} -> {_value(new) or '-'}")
    lines += ["", "- ARTH Project Management Platform"]
    return "\n".join(lines)


def notify_task_event(
    db: Session,
    event: TaskEvent,
    task: Task,
    actor: User | None,
    changes: dict | None = None,
    exclude_user_ids: set[int] | None = None,
) -> list[int]:
    """Create one 'pending' notification per recipient.

    `changes` example: {"status": ("Todo", "In Progress")}
    `exclude_user_ids`: people who must NOT get this email (e.g. already notified)
    Call this BEFORE deleting a task (we need its data for the email).
    Returns the new notification ids -> pass them to deliver_notifications().
    """
    notifications = []
    for recipient in _recipients(event, task, actor, exclude_user_ids or set()):
        notification = Notification(
            user_id=recipient.id,
            # for a deleted task we don't keep the link (the row will be gone)
            task_id=None if event == TaskEvent.DELETED else task.id,
            project_id=task.project_id,  # kept even for deleted tasks -> "Open project"
            event_type=event.value,
            recipient_email=recipient.email,
            subject=f"[ARTH PM] {SUBJECTS[event].format(title=task.title, project=task.project.name)}",
            body=_build_body(event, task, actor, recipient, changes),
            status="pending",
        )
        db.add(notification)
        notifications.append(notification)

    db.flush()  # send INSERTs now so each row gets its id (commit is done by the caller)
    return [n.id for n in notifications]


# ---------------------------------------------------------------------------
# Phase 1 (project event) - "you were added to a project"
# ---------------------------------------------------------------------------
MEMBER_ADDED = "member_added"


def notify_member_added(db: Session, project: Project, new_member: User, actor: User) -> list[int]:
    """Create one 'pending' notification for the person who was just added.

    Not about a task, so task_id stays empty. Returns the notification id(s)
    -> pass them to deliver_notifications(), same as task events.
    """
    if new_member.id == actor.id:  # never email someone about their own action
        return []

    body = "\n".join([
        f"Hi {new_member.name},",
        "",
        f"{actor.name} added you to the project \"{project.name}\".",
        "",
        f"Project:      {project.name}",
        f"Description:  {project.description or '-'}",
        f"Owner:        {project.owner.name}",
        "",
        "You can now see this project and its tasks in ARTH PM.",
        "",
        "- ARTH Project Management Platform",
    ])
    notification = Notification(
        user_id=new_member.id,
        task_id=None,
        project_id=project.id,  # the app shows an "Open project" link
        event_type=MEMBER_ADDED,
        recipient_email=new_member.email,
        subject=f"[ARTH PM] You were added to project: {project.name}",
        body=body,
        status="pending",
    )
    db.add(notification)
    db.flush()  # get the id now (commit is done by the caller)
    return [notification.id]


# ---------------------------------------------------------------------------
# Phase 2 - actually send (runs in the background after the response)
# ---------------------------------------------------------------------------
def deliver_notifications(engine: Engine, notification_ids: list[int]) -> None:
    """Send the emails for these notification ids and record the result.

    We receive the database ENGINE (not a session) because the request's
    session is already closed when background tasks run - so we open our own.
    """
    if not notification_ids:
        return

    with Session(engine) as db:
        notifications = db.scalars(select(Notification).where(Notification.id.in_(notification_ids))).all()

        for notification in notifications:
            if not settings.EMAIL_ENABLED:
                notification.status = "skipped"
                logger.info("Email disabled - skipped '%s' to %s", notification.subject, notification.recipient_email)
                continue
            try:
                email_sender.send_email(notification.recipient_email, notification.subject, notification.body)
                notification.status = "sent"
                notification.sent_at = datetime.now(timezone.utc)
            except Exception as exc:  # any SMTP / network problem
                # A failed email must NEVER break the app - record it and move on.
                notification.status = "failed"
                notification.error = str(exc)[:1000]
                logger.warning("Email to %s failed: %s", notification.recipient_email, exc)

        db.commit()


# ---------------------------------------------------------------------------
# Read - "my notifications"
# ---------------------------------------------------------------------------
def list_my_notifications(
    db: Session, current_user: User, page: int, limit: int
) -> PaginatedData[NotificationResponse]:
    query = select(Notification).where(Notification.user_id == current_user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(
        query.order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return PaginatedData[NotificationResponse](
        items=[NotificationResponse.model_validate(n) for n in items],
        total=total,
        page=page,
        limit=limit,
        total_pages=math.ceil(total / limit) if total else 0,
    )


# ---------------------------------------------------------------------------
# Read / unread  (the red badge in the sidebar)
# Every query has "user_id == current_user.id", so a user can only ever see
# or change THEIR OWN notifications. Someone else's id gives 404 - we don't
# even reveal that it exists.
# ---------------------------------------------------------------------------
def count_unread(db: Session, current_user: User) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == current_user.id, Notification.read_at.is_(None))
    )


def mark_as_read(db: Session, current_user: User, notification_id: int) -> NotificationResponse:
    notification = db.scalar(
        select(Notification).where(Notification.id == notification_id, Notification.user_id == current_user.id)
    )
    if notification is None:
        raise NotFoundError("Notification not found")
    if notification.read_at is None:  # reading it twice keeps the first time
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)
    return NotificationResponse.model_validate(notification)


def mark_all_as_read(db: Session, current_user: User) -> int:
    """Returns how many notifications were changed."""
    result = db.execute(
        update(Notification)
        .where(Notification.user_id == current_user.id, Notification.read_at.is_(None))
        .values(read_at=datetime.now(timezone.utc))
    )
    db.commit()
    return result.rowcount
