/*
 * A list of activity log entries with paging. Used in two places:
 *   - the "Activity" tab on a project page   (one project's timeline)
 *   - the "Activity" page in the sidebar      (my feed, all projects)
 *
 * The API sends plain fields (actor_name, action, target_name, details);
 * describe() below turns them into a readable sentence.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Icon from "./Icon";
import { EmptyState, ErrorMessage, Pagination, Skeleton } from "./ui";
import { formatDateTime, getErrorMessage } from "../utils/helpers";

// action -> icon + color (same colors as the Notifications page)
const ACTION_STYLE = {
  project_created: { icon: "folder", tone: "indigo" },
  project_deleted: { icon: "trash", tone: "red" },
  member_added: { icon: "users", tone: "green" },
  member_removed: { icon: "users", tone: "red" },
  task_created: { icon: "plus", tone: "indigo" },
  task_assigned: { icon: "users", tone: "sky" },
  task_status_changed: { icon: "activity", tone: "amber" },
  task_deleted: { icon: "trash", tone: "red" },
};

/* Task title: a link while the task still exists, plain text after it was deleted. */
function TaskName({ entry }) {
  const title = `"${entry.target_name}"`;
  return entry.task_id ? <Link to={`/tasks/${entry.task_id}`}>{title}</Link> : <strong>{title}</strong>;
}

/* The sentence for one entry, e.g.  Raj moved "Login page" from Todo to In Progress */
function describe(entry) {
  const who = <strong>{entry.actor_name}</strong>;
  switch (entry.action) {
    case "project_created":
      return <>{who} created the project</>;
    case "project_deleted":
      return <>{who} deleted the project</>;
    case "member_added":
      return <>{who} added <strong>{entry.target_name}</strong> to the project</>;
    case "member_removed":
      return <>{who} removed <strong>{entry.target_name}</strong> from the project</>;
    case "task_created":
      return (
        <>
          {who} created task <TaskName entry={entry} />
          {entry.details && <> and assigned it to <strong>{entry.details}</strong></>}
        </>
      );
    case "task_assigned":
      return entry.details ? (
        <>{who} assigned <TaskName entry={entry} /> to <strong>{entry.details}</strong></>
      ) : (
        <>{who} unassigned <TaskName entry={entry} /></>
      );
    case "task_status_changed": {
      const [from, to] = (entry.details || "").split(" -> ");
      return <>{who} moved <TaskName entry={entry} /> from <strong>{from}</strong> to <strong>{to}</strong></>;
    }
    case "task_deleted":
      return <>{who} deleted task <TaskName entry={entry} /></>;
    default:
      return <>{who} - {entry.action}</>;
  }
}

/* Project name for the feed: a link while it exists, "(deleted)" after. */
function ProjectName({ entry }) {
  if (entry.project_id) return <Link to={`/projects/${entry.project_id}`}>{entry.project_name}</Link>;
  return (
    <span>
      {entry.project_name} <span className="muted">(deleted)</span>
    </span>
  );
}

/**
 * fetchPage(params) -> Promise of { items, page, total, total_pages }
 * showProject      -> show which project each entry belongs to (the feed)
 */
export default function ActivityFeed({ fetchPage, showProject = false, emptyText }) {
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setResult(await fetchPage({ page, limit: 15 }));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [fetchPage, page]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <Skeleton rows={4} height={52} />;
  if (error) return <ErrorMessage message={error} onRetry={load} />;
  if (!result || result.items.length === 0) {
    return <EmptyState icon="activity" title="No activity yet" text={emptyText} />;
  }

  return (
    <>
      <ul className="activity-list">
        {result.items.map((entry) => {
          const style = ACTION_STYLE[entry.action] || { icon: "activity", tone: "indigo" };
          return (
            <li key={entry.id} className="activity-item">
              <span className={`stat-icon small tone-${style.tone}`}>
                <Icon name={style.icon} />
              </span>
              <div className="activity-text">
                <span>{describe(entry)}</span>
                <span className="muted small">
                  {showProject && (
                    <>
                      <ProjectName entry={entry} /> ·{" "}
                    </>
                  )}
                  {formatDateTime(entry.created_at)}
                </span>
              </div>
            </li>
          );
        })}
      </ul>
      <Pagination page={result.page} totalPages={result.total_pages} total={result.total} onChange={setPage} />
    </>
  );
}
