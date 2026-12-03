"""
"DEADLINE APPROACHING" REMINDERS  (assignment bonus 20.4: notify users when
"a task deadline is approaching").

WHAT
  Find tasks that are due soon and not finished, and email the assignee +
  creator ONE reminder per due date.

  "Due soon" = due date is between today and today + DEADLINE_REMINDER_DAYS
               (default 1 -> due today or tomorrow). Overdue tasks are not
               "approaching" any more, so they are skipped.

WHEN
  A small background loop started with the app (see main.py "lifespan"):
  it runs once at startup and then every DEADLINE_CHECK_INTERVAL_MINUTES.
  Can also be run by hand / from a cron job:
      python -m app.services.reminder_service

NO DUPLICATES
  After sending, we store the task's due date in task.due_reminder_sent_for.
  Next check: due_reminder_sent_for == due_date -> already reminded, skip.
  If someone MOVES the due date, the values differ -> a new reminder.

Only standard library + SQLAlchemy: no extra scheduler package (Celery,
APScheduler) is needed for one simple hourly job.
"""

import asyncio
import logging
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import Engine, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Task, TaskStatus
from app.services.notification_service import TaskEvent, deliver_notifications, notify_task_event

logger = logging.getLogger(__name__)


def _start_of(day: date) -> datetime:
    """Due dates are stored as midnight UTC, so compare with midnight UTC."""
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


def send_due_soon_reminders(engine: Engine, today: date | None = None) -> int:
    """Run ONE check. Returns how many reminder emails were created.

    `today` can be passed in by tests; normally it is the current UTC date.
    """
    today = today or datetime.now(timezone.utc).date()
    window_start = _start_of(today)                                                # today 00:00
    window_end = _start_of(today + timedelta(days=settings.DEADLINE_REMINDER_DAYS + 1))  # exclusive

    with Session(engine) as db:
        tasks = db.scalars(
            select(Task).where(
                Task.status != TaskStatus.COMPLETED,
                Task.due_date >= window_start,
                Task.due_date < window_end,
                # not reminded yet for THIS due date
                or_(Task.due_reminder_sent_for.is_(None), Task.due_reminder_sent_for != Task.due_date),
            )
        ).all()

        notification_ids: list[int] = []
        for task in tasks:
            # actor=None -> sent by the system, nobody is excluded
            notification_ids += notify_task_event(db, TaskEvent.DUE_SOON, task, actor=None)
            task.due_reminder_sent_for = task.due_date  # remember: done for this date
        db.commit()  # notifications + "reminded" marks saved together

    # Phase 2: actually send the emails (same function the API uses)
    deliver_notifications(engine, notification_ids)
    if tasks:
        logger.info("Deadline reminders: %s task(s), %s email(s)", len(tasks), len(notification_ids))
    return len(notification_ids)


async def run_reminder_loop(engine: Engine) -> None:
    """Started by main.py when the app starts; stopped when the app stops."""
    interval_seconds = settings.DEADLINE_CHECK_INTERVAL_MINUTES * 60
    logger.info("Deadline reminder job started (every %s min)", settings.DEADLINE_CHECK_INTERVAL_MINUTES)
    while True:
        try:
            # The check uses normal (blocking) database + SMTP code, so run it
            # in a worker thread - the API keeps answering requests meanwhile.
            await asyncio.to_thread(send_due_soon_reminders, engine)
        except Exception:  # a failed check must never stop the loop or the app
            logger.exception("Deadline reminder check failed")
        await asyncio.sleep(interval_seconds)


if __name__ == "__main__":
    # Manual run:  python -m app.services.reminder_service
    from app.database.connection import engine

    count = send_due_soon_reminders(engine)
    print(f"Deadline reminders created: {count}")
