/*
 * The emails this user received about task events and project invites.
 * Unread ones are highlighted; opening one marks it as read, and the
 * red badge in the sidebar goes down (see hooks/useUnreadCount.js).
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { notificationsApi } from "../api/endpoints";
import Icon from "../components/Icon";
import { EmptyState, ErrorMessage, Pagination, Skeleton } from "../components/ui";
import { useFeedback } from "../context/FeedbackContext";
import { notifyUnreadChanged } from "../hooks/useUnreadCount";
import { formatDateTime, getErrorMessage } from "../utils/helpers";

const STATUS_TEXT = { sent: "Email sent", failed: "Email failed", skipped: "Email disabled", pending: "Sending..." };

// event type -> icon + color
const EVENT_STYLE = {
  task_created: { icon: "plus", tone: "indigo" },
  task_assigned: { icon: "users", tone: "sky" },
  task_updated: { icon: "edit", tone: "amber" },
  task_status_changed: { icon: "activity", tone: "sky" },
  task_completed: { icon: "checkCircle", tone: "green" },
  task_deleted: { icon: "trash", tone: "red" },
  member_added: { icon: "folder", tone: "green" }, // "You were added to project X"
  task_due_soon: { icon: "clock", tone: "amber" }, // "Deadline approaching"
};

export default function NotificationsPage() {
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [openId, setOpenId] = useState(null); // which notification is expanded
  const { toast } = useFeedback();

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setResult(await notificationsApi.list({ page, limit: 10 }));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    load();
  }, [load]);

  // replace one item in the list after the API changed it
  function replaceItem(updated) {
    setResult((r) => ({ ...r, items: r.items.map((n) => (n.id === updated.id ? updated : n)) }));
  }

  // Click on a notification: open/close it; the first open marks it as read
  async function toggle(notification) {
    const opening = openId !== notification.id;
    setOpenId(opening ? notification.id : null);
    if (opening && !notification.is_read) {
      try {
        replaceItem(await notificationsApi.markRead(notification.id));
        notifyUnreadChanged(); // sidebar badge updates right away
      } catch {
        // not critical - it stays unread and can be opened again
      }
    }
  }

  async function markAllRead() {
    try {
      await notificationsApi.markAllRead();
      notifyUnreadChanged();
      toast.success("All notifications marked as read");
      load(); // reload the page of items so they are no longer highlighted
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  }

  const hasUnread = result?.items.some((n) => !n.is_read);

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Notifications</h1>
          <p className="muted">Emails sent to you about your projects and tasks. Click one to read it.</p>
        </div>
        {hasUnread && (
          <button className="btn" onClick={markAllRead}>
            <Icon name="check" /> Mark all as read
          </button>
        )}
      </div>

      {loading && <Skeleton rows={4} height={64} />}
      <ErrorMessage message={error} onRetry={load} />

      {!loading && !error && result?.items.length === 0 && (
        <div className="card">
          <EmptyState icon="bell" title="No notifications yet" text="You'll be notified by email when tasks you're involved in change." />
        </div>
      )}

      {!loading && !error && result?.items.length > 0 && (
        <>
          <ul className="notification-list">
            {result.items.map((n) => {
              const style = EVENT_STYLE[n.event_type] || { icon: "bell", tone: "indigo" };
              const open = openId === n.id;
              return (
                <li key={n.id} className={`notification ${open ? "open" : ""} ${n.is_read ? "" : "unread"}`}>
                  <button className="notification-head" onClick={() => toggle(n)} aria-expanded={open}>
                    <span className={`stat-icon small tone-${style.tone}`}>
                      <Icon name={style.icon} />
                    </span>
                    <span className="notification-text">
                      <strong>{n.subject.replace("[ARTH PM] ", "")}</strong>
                      <span className="muted small">
                        {formatDateTime(n.created_at)} · <span className={`email-${n.status}`}>{STATUS_TEXT[n.status]}</span>
                      </span>
                    </span>
                    {!n.is_read && <span className="unread-dot" title="Unread" aria-label="Unread" />}
                    <Icon name={open ? "x" : "chevronRight"} className="muted" />
                  </button>
                  {open && (
                    <div className="notification-body">
                      <pre className="email-body">{n.body}</pre>
                      {/* task still exists -> open the task; otherwise open its project */}
                      {n.task_id ? (
                        <Link to={`/tasks/${n.task_id}`} className="link-arrow">
                          Open task <Icon name="arrowRight" />
                        </Link>
                      ) : n.project_id ? (
                        <Link to={`/projects/${n.project_id}`} className="link-arrow">
                          Open project <Icon name="arrowRight" />
                        </Link>
                      ) : null}
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
          <Pagination page={result.page} totalPages={result.total_pages} total={result.total} onChange={setPage} />
        </>
      )}
    </>
  );
}
