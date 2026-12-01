/*
 * One task: all its details, a status dropdown, edit and delete.
 *
 * What the user may do comes from task.permissions (computed by the
 * backend PBAC engine): can_update / can_delete / can_complete.
 */
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { membersApi, tasksApi } from "../api/endpoints";
import TaskForm from "../components/TaskForm";
import { ErrorMessage, Loader, Modal, PriorityBadge, StatusBadge, SuccessMessage } from "../components/ui";
import { formatDate, formatDateTime, getErrorMessage, STATUSES } from "../utils/helpers";

export default function TaskDetailsPage() {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const [task, setTask] = useState(null);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");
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

  function flash(message) {
    setNotice(message);
    setTimeout(() => setNotice(""), 3000);
  }

  async function handleStatusChange(event) {
    const newStatus = event.target.value;
    setSavingStatus(true);
    setActionError("");
    try {
      setTask(await tasksApi.updateStatus(task.id, newStatus));
      flash(`Status changed to ${newStatus}`);
    } catch (err) {
      // e.g. 422 "A task must have an assignee before it can be completed"
      setActionError(getErrorMessage(err));
    } finally {
      setSavingStatus(false);
    }
  }

  async function handleUpdate(data) {
    setTask(await tasksApi.update(task.id, data));
    setEditing(false);
    flash("Task updated");
  }

  async function handleDelete() {
    if (!window.confirm(`Delete task "${task.title}"?`)) return;
    try {
      await tasksApi.remove(task.id);
      navigate(`/projects/${task.project_id}`);
    } catch (err) {
      setActionError(getErrorMessage(err));
    }
  }

  if (loading) return <Loader />;
  if (loadError) return <ErrorMessage message={loadError} onRetry={load} />;

  const { permissions } = task;

  return (
    <>
      <p className="breadcrumb">
        <Link to="/projects">Projects</Link> / <Link to={`/projects/${task.project_id}`}>{task.project_name}</Link> / Task
      </p>

      <div className="page-header">
        <div>
          <h1>{task.title}</h1>
          <div className="badges">
            <StatusBadge status={task.status} />
            <PriorityBadge priority={task.priority} />
            {task.is_overdue && <span className="badge badge-high">Overdue</span>}
          </div>
        </div>
        <div className="actions">
          {permissions.can_update && (
            <button className="btn" onClick={() => setEditing(true)}>
              Edit
            </button>
          )}
          {permissions.can_delete && (
            <button className="btn btn-danger" onClick={handleDelete}>
              Delete
            </button>
          )}
        </div>
      </div>

      <SuccessMessage message={notice} />
      <ErrorMessage message={actionError} />

      <div className="two-columns">
        <section className="card">
          <h2>Description</h2>
          <p className="description">{task.description || <span className="muted">No description yet.</span>}</p>
        </section>

        <section className="card">
          <h2>Details</h2>
          <dl className="details">
            <dt>Status</dt>
            <dd>
              {permissions.can_update ? (
                <select value={task.status} onChange={handleStatusChange} disabled={savingStatus} aria-label="Change status">
                  {STATUSES.map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              ) : (
                <StatusBadge status={task.status} />
              )}
              {permissions.can_update && !permissions.can_complete && task.status !== "Completed" && (
                <span className="hint">Needs an assignee and a description before it can be completed.</span>
              )}
            </dd>
            <dt>Assignee</dt>
            <dd>{task.assignee ? task.assignee.name : <span className="muted">Unassigned</span>}</dd>
            <dt>Created by</dt>
            <dd>{task.creator.name}</dd>
            <dt>Due date</dt>
            <dd className={task.is_overdue ? "overdue" : ""}>{formatDate(task.due_date)}</dd>
            <dt>Created</dt>
            <dd>{formatDateTime(task.created_at)}</dd>
            <dt>Last updated</dt>
            <dd>{formatDateTime(task.updated_at)}</dd>
          </dl>
          {!permissions.can_update && (
            <p className="hint">Only the task creator or the assignee can change this task.</p>
          )}
          {!permissions.can_delete && permissions.can_update && (
            <p className="hint">Only the project owner can delete tasks, and only while they are in Todo.</p>
          )}
        </section>
      </div>

      {editing && (
        <Modal title="Edit task" onClose={() => setEditing(false)}>
          <TaskForm initial={task} members={members} onSubmit={handleUpdate} onCancel={() => setEditing(false)} />
        </Modal>
      )}
    </>
  );
}
