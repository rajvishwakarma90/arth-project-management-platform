/*
 * One task: title, description, a status switcher, properties panel,
 * edit and delete.
 *
 * What the user may do comes from task.permissions (computed by the
 * backend PBAC engine): can_update / can_delete / can_complete.
 */
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { membersApi, tasksApi } from "../api/endpoints";
import Avatar from "../components/Avatar";
import BackButton from "../components/BackButton";
import Icon from "../components/Icon";
import TaskForm from "../components/TaskForm";
import { ErrorMessage, Modal, PriorityBadge, Skeleton, StatusBadge } from "../components/ui";
import { useFeedback } from "../context/FeedbackContext";
import { formatDate, formatDateTime, getErrorMessage, STATUSES } from "../utils/helpers";

export default function TaskDetailsPage() {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const { toast, confirm } = useFeedback();
  const [task, setTask] = useState(null);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [ruleError, setRuleError] = useState("");
  const [editing, setEditing] = useState(false);
  const [savingStatus, setSavingStatus] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError("");
    try {
      const data = await tasksApi.get(taskId);
      setTask(data);
      setMembers(await membersApi.list(data.project_id));
    } catch (err) {
      setLoadError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [taskId]);

  useEffect(() => {
    load();
  }, [load]);

  async function changeStatus(newStatus) {
    if (newStatus === task.status) return;
    setSavingStatus(true);
    setRuleError("");
    try {
      setTask(await tasksApi.updateStatus(task.id, newStatus));
      toast.success(`Status changed to ${newStatus}`);
    } catch (err) {
      // e.g. 422 "A task must have an assignee before it can be completed"
      const message = getErrorMessage(err);
      setRuleError(message);
      toast.error(message);
    } finally {
      setSavingStatus(false);
    }
  }

  async function handleUpdate(data) {
    setTask(await tasksApi.update(task.id, data));
    setEditing(false);
    setRuleError("");
    toast.success("Task updated");
  }

  async function handleDelete() {
    const ok = await confirm({
      title: `Delete "${task.title}"?`,
      message: "The creator and assignee will be notified by email. This cannot be undone.",
      confirmText: "Delete task",
      danger: true,
    });
    if (!ok) return;
    try {
      await tasksApi.remove(task.id);
      toast.success("Task deleted");
      navigate(`/projects/${task.project_id}`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  }

  if (loading) return <Skeleton rows={3} height={120} />;
  if (loadError) return <ErrorMessage message={loadError} onRetry={load} />;

  const { permissions } = task;

  return (
    <>
      <div className="page-nav">
        <BackButton fallback={`/projects/${task.project_id}`} />
        <nav className="breadcrumb" aria-label="Breadcrumb">
          <Link to="/projects">Projects</Link>
          <Icon name="chevronRight" />
          <Link to={`/projects/${task.project_id}`}>{task.project_name}</Link>
          <Icon name="chevronRight" />
          <span>Task #{task.id}</span>
        </nav>
      </div>

      <div className="page-header">
        <div>
          <h1>{task.title}</h1>
          <div className="badges">
            <StatusBadge status={task.status} />
            <PriorityBadge priority={task.priority} />
            {task.is_overdue && (
              <span className="badge badge-high">
                <Icon name="clock" /> Overdue
              </span>
            )}
          </div>
        </div>
        <div className="actions">
          {permissions.can_update && (
            <button className="btn" onClick={() => setEditing(true)}>
              <Icon name="edit" /> Edit
            </button>
          )}
          {permissions.can_delete && (
            <button className="btn btn-danger" onClick={handleDelete}>
              <Icon name="trash" /> Delete
            </button>
          )}
        </div>
      </div>

      <div className="task-layout">
        <div className="task-main">
          {/* Status switcher */}
          <section className="card">
            <div className="card-head">
              <h2>Status</h2>
              {savingStatus && <span className="spinner" />}
            </div>
            {permissions.can_update ? (
              <>
                <div className="status-switch" role="radiogroup" aria-label="Task status">
                  {STATUSES.map((s) => (
                    <button
                      key={s}
                      role="radio"
                      aria-checked={task.status === s}
                      className={`status-option opt-${s.replace(" ", "-").toLowerCase()} ${task.status === s ? "active" : ""}`}
                      onClick={() => changeStatus(s)}
                      disabled={savingStatus}
                    >
                      {task.status === s && <Icon name="check" />}
                      {s}
                    </button>
                  ))}
                </div>
                {/* Kept for keyboard users + automated tests */}
                <select className="sr-only" value={task.status} onChange={(e) => changeStatus(e.target.value)} aria-label="Change status">
                  {STATUSES.map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </>
            ) : (
              <p className="hint">
                <Icon name="lock" /> Only the task creator or the assignee can change this task.
              </p>
            )}
            {ruleError && (
              <div className="alert alert-error rule-error" role="alert">
                <Icon name="alert" />
                <span>{ruleError}</span>
              </div>
            )}
            {permissions.can_update && !permissions.can_complete && task.status !== "Completed" && !ruleError && (
              <p className="hint">
                <Icon name="alert" /> To complete this task it needs an assignee and a description.
              </p>
            )}
          </section>

          <section className="card">
            <h2>Description</h2>
            <p className="description">{task.description || <span className="muted">No description yet.</span>}</p>
          </section>
        </div>

        {/* Properties */}
        <aside className="card task-side">
          <h2>Details</h2>
          <dl className="details">
            <dt>
              <Icon name="users" /> Assignee
            </dt>
            <dd>
              {task.assignee ? (
                <span className="person">
                  <Avatar name={task.assignee.name} size={24} /> {task.assignee.name}
                </span>
              ) : (
                <span className="muted">Unassigned</span>
              )}
            </dd>
            <dt>
              <Icon name="edit" /> Created by
            </dt>
            <dd>
              <span className="person">
                <Avatar name={task.creator.name} size={24} /> {task.creator.name}
              </span>
            </dd>
            <dt>
              <Icon name="calendar" /> Due date
            </dt>
            <dd className={task.is_overdue ? "overdue" : ""}>{formatDate(task.due_date)}</dd>
            <dt>
              <Icon name="folder" /> Project
            </dt>
            <dd>
              <Link to={`/projects/${task.project_id}`}>{task.project_name}</Link>
            </dd>
            <dt>
              <Icon name="clock" /> Created
            </dt>
            <dd>{formatDateTime(task.created_at)}</dd>
            <dt>
              <Icon name="activity" /> Updated
            </dt>
            <dd>{formatDateTime(task.updated_at)}</dd>
          </dl>

          <div className="permissions-box">
            <span className="small strong">
              <Icon name="shield" /> Your permissions
            </span>
            <ul>
              <li className={permissions.can_update ? "yes" : "no"}>
                <Icon name={permissions.can_update ? "check" : "x"} /> Edit &amp; change status
              </li>
              <li className={permissions.can_complete ? "yes" : "no"}>
                <Icon name={permissions.can_complete ? "check" : "x"} /> Mark as completed
              </li>
              <li className={permissions.can_delete ? "yes" : "no"}>
                <Icon name={permissions.can_delete ? "check" : "x"} /> Delete
              </li>
            </ul>
            <span className="hint">Decided by the server's access policies.</span>
          </div>
        </aside>
      </div>

      {editing && (
        <Modal title="Edit task" onClose={() => setEditing(false)}>
          <TaskForm initial={task} members={members} onSubmit={handleUpdate} onCancel={() => setEditing(false)} />
        </Modal>
      )}
    </>
  );
}
