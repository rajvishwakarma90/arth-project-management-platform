/*
 * The emails this user received about task events.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { notificationsApi } from "../api/endpoints";
import { EmptyState, ErrorMessage, Loader, Pagination } from "../components/ui";
import { formatDateTime, getErrorMessage } from "../utils/helpers";

const STATUS_TEXT = { sent: "Email sent", failed: "Email failed", skipped: "Email disabled", pending: "Sending..." };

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
          <p className="muted">Emails sent to you about task changes.</p>
        </div>
      </div>

      {loading && <Loader />}
      <ErrorMessage message={error} onRetry={load} />

      {!loading && !error && result?.items.length === 0 && (
        <EmptyState title="No notifications yet" text="You'll be notified when tasks you're involved in change." />
      )}

      {!loading && !error && result?.items.length > 0 && (
        <>
          <ul className="notification-list">
            {result.items.map((n) => (
              <li key={n.id} className="card">
                <button className="notification-head" onClick={() => setOpenId(openId === n.id ? null : n.id)}>
                  <strong>{n.subject.replace("[ARTH PM] ", "")}</strong>
                  <span className="muted small">
                    {formatDateTime(n.created_at)} · <span className={`email-${n.status}`}>{STATUS_TEXT[n.status]}</span>
                  </span>
                </button>
                {openId === n.id && (
                  <>
                    <pre className="email-body">{n.body}</pre>
                    {n.task_id && <Link to={`/tasks/${n.task_id}`}>Open task →</Link>}
                  </>
                )}
              </li>
            ))}
          </ul>
          <Pagination page={result.page} totalPages={result.total_pages} total={result.total} onChange={setPage} />
        </>
      )}
    </>
  );
}
