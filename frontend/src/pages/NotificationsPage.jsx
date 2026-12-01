/*
 * The emails this user received about task events.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { notificationsApi } from "../api/endpoints";
import Icon from "../components/Icon";
import { EmptyState, ErrorMessage, Pagination, Skeleton } from "../components/ui";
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
};

export default function NotificationsPage() {
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [openId, setOpenId] = useState(null); // which notification is expanded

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

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Notifications</h1>
          <p className="muted">Emails sent to you about changes to your tasks. Click one to read it.</p>
        </div>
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
                <li key={n.id} className={`notification ${open ? "open" : ""}`}>
                  <button className="notification-head" onClick={() => setOpenId(open ? null : n.id)} aria-expanded={open}>
                    <span className={`stat-icon small tone-${style.tone}`}>
                      <Icon name={style.icon} />
                    </span>
                    <span className="notification-text">
                      <strong>{n.subject.replace("[ARTH PM] ", "")}</strong>
                      <span className="muted small">
                        {formatDateTime(n.created_at)} · <span className={`email-${n.status}`}>{STATUS_TEXT[n.status]}</span>
                      </span>
                    </span>
                    <Icon name={open ? "x" : "chevronRight"} className="muted" />
                  </button>
                  {open && (
                    <div className="notification-body">
                      <pre className="email-body">{n.body}</pre>
                      {n.task_id && (
                        <Link to={`/tasks/${n.task_id}`} className="link-arrow">
                          Open task <Icon name="arrowRight" />
                        </Link>
                      )}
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
