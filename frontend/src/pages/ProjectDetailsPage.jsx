/*
 * One project: header with progress, its tasks as a KANBAN BOARD (default)
 * or a LIST, its ACTIVITY timeline, and the members panel.
 *
 * Buttons are shown only when the PBAC rules allow them
 * (project.is_owner / task.permissions from the API). The backend checks
 * again on every request anyway.
 */
import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { activityApi, membersApi, projectsApi, tasksApi } from "../api/endpoints";
import ActivityFeed from "../components/ActivityFeed";
import Avatar from "../components/Avatar";
import BackButton from "../components/BackButton";
import DocumentsPanel from "../components/DocumentsPanel";
import Icon from "../components/Icon";
import KanbanBoard from "../components/KanbanBoard";
import ProjectForm from "../components/ProjectForm";
import TaskFilters from "../components/TaskFilters";
import TaskForm from "../components/TaskForm";
import TaskTable from "../components/TaskTable";
import { EmptyState, ErrorMessage, Modal, Pagination, ProgressBar, Skeleton } from "../components/ui";
import { useFeedback } from "../context/FeedbackContext";
import useDebounce from "../hooks/useDebounce";
import useTaskList from "../hooks/useTaskList";
import { cleanParams, formatDate, getErrorMessage } from "../utils/helpers";

export default function ProjectDetailsPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { toast, confirm } = useFeedback();
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedView = searchParams.get("view");
  const view = ["list", "activity"].includes(requestedView) ? requestedView : "board";

  const [project, setProject] = useState(null);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modal, setModal] = useState(null); // "edit-project" | "new-task" | null

  // ---- load project + members ----
  const loadProject = useCallback(async () => {
    setError("");
    try {
      const [projectData, memberData] = await Promise.all([projectsApi.get(projectId), membersApi.list(projectId)]);
      setProject(projectData);
      setMembers(memberData);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    setLoading(true);
    loadProject();
  }, [loadProject]);

  // ---- LIST view: filters + pagination ----
  const fetchTasks = useCallback((params) => tasksApi.listForProject(projectId, params), [projectId]);
  const list = useTaskList(fetchTasks);

  // ---- BOARD view: all tasks of the project (max 100), search + priority filter ----
  const [boardFilters, setBoardFilters] = useState({ search: "", priority: "" });
  const boardSearch = useDebounce(boardFilters.search);
  const [boardTasks, setBoardTasks] = useState([]);
  const [boardLoading, setBoardLoading] = useState(true);

  const loadBoard = useCallback(async () => {
    try {
      const data = await tasksApi.listForProject(
        projectId,
        cleanParams({ search: boardSearch, priority: boardFilters.priority, sort_by: "priority", order: "desc", limit: 100 })
      );
      setBoardTasks(data.items);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBoardLoading(false);
    }
  }, [projectId, boardSearch, boardFilters.priority, toast]);

  useEffect(() => {
    loadBoard();
  }, [loadBoard]);

  function refreshAll() {
    loadProject();
    loadBoard();
    list.reload();
  }

  // ---- ACTIVITY tab: one page of this project's timeline ----
  const fetchActivity = useCallback((params) => activityApi.listForProject(projectId, params), [projectId]);

  // ---- drag & drop on the board ----
  async function handleMove(task, newStatus) {
    const previous = boardTasks;
    // "optimistic update": move the card immediately, undo if the API says no
    setBoardTasks((tasks) => tasks.map((t) => (t.id === task.id ? { ...t, status: newStatus } : t)));
    try {
      const updated = await tasksApi.updateStatus(task.id, newStatus);
      setBoardTasks((tasks) => tasks.map((t) => (t.id === task.id ? updated : t)));
      toast.success(`"${task.title}" moved to ${newStatus}`);
      loadProject(); // progress bar changed
      list.reload();
    } catch (err) {
      setBoardTasks(previous); // card jumps back
      toast.error(getErrorMessage(err)); // e.g. "A task must have an assignee before it can be completed"
    }
  }

  // ---- project actions ----
  async function handleUpdateProject(data) {
    setProject(await projectsApi.update(projectId, data));
    setModal(null);
    toast.success("Project updated");
  }

  async function handleDeleteProject() {
    const ok = await confirm({
      title: `Delete "${project.name}"?`,
      message: "The project and ALL its tasks will be deleted. This cannot be undone.",
      confirmText: "Delete project",
      danger: true,
    });
    if (!ok) return;
    try {
      await projectsApi.remove(projectId);
      toast.success("Project deleted");
      navigate("/projects");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  }

  async function handleCreateTask(data) {
    await tasksApi.create(projectId, data);
    setModal(null);
    toast.success("Task created - the people involved will get an email");
    refreshAll();
  }

  // "Try again": show the loading skeleton first, then load again.
  // (Calling loadProject alone cleared the error while project was still
  //  empty, so the page tried to draw project.name and went blank.)
  function retryLoad() {
    setLoading(true);
    loadProject();
  }

  if (loading) return <Skeleton rows={4} height={90} />;
  // Never draw the page without a project (e.g. 403 for a non-member).
  if (!project) return <ErrorMessage message={error || "Project could not be loaded"} onRetry={retryLoad} />;

  return (
    <>
      <div className="page-nav">
        <BackButton fallback="/projects" />
      </div>
      <div className="page-header project-header">
        <div className="project-title">
          <span className="project-icon large">{project.name[0]?.toUpperCase()}</span>
          <div>
            <h1>{project.name}</h1>
            <p className="muted">
              {project.description || "No description"} · Owner {project.owner.name} · Created {formatDate(project.created_at)}
            </p>
          </div>
        </div>
        <div className="actions">
          {project.is_owner && (
            <>
              <button className="btn" onClick={() => setModal("edit-project")}>
                <Icon name="edit" /> Edit
              </button>
              <button className="btn btn-danger" onClick={handleDeleteProject}>
                <Icon name="trash" /> Delete
              </button>
            </>
          )}
          <button className="btn btn-primary" onClick={() => setModal("new-task")}>
            <Icon name="plus" /> New task
          </button>
        </div>
      </div>

      <div className="project-progress card">
        <div>
          <span className="muted small">Progress</span>
          <strong>
            {project.completed_task_count} of {project.task_count} tasks completed
          </strong>
        </div>
        <ProgressBar value={project.completed_task_count} total={project.task_count} />
      </div>

      <div className="project-layout">
        {/* ---------------- Tasks ---------------- */}
        <section className="project-tasks">
          <div className="toolbar">
            <div className="view-toggle" role="tablist" aria-label="View">
              <button role="tab" aria-selected={view === "board"} className={view === "board" ? "active" : ""}
                onClick={() => setSearchParams({ view: "board" })}>
                <Icon name="board" /> Board
              </button>
              <button role="tab" aria-selected={view === "list"} className={view === "list" ? "active" : ""}
                onClick={() => setSearchParams({ view: "list" })}>
                <Icon name="list" /> List
              </button>
              <button role="tab" aria-selected={view === "activity"} className={view === "activity" ? "active" : ""}
                onClick={() => setSearchParams({ view: "activity" })}>
                <Icon name="activity" /> Activity
              </button>
            </div>
            {view === "board" && (
              <TaskFilters
                filters={boardFilters}
                onChange={(field, value) => setBoardFilters((f) => ({ ...f, [field]: value }))}
                hideStatus
                hideSort
              />
            )}
          </div>

          {view === "activity" ? (
            <div className="card">
              <ActivityFeed fetchPage={fetchActivity} emptyText="Project events will appear here." />
            </div>
          ) : view === "board" ? (
            boardLoading ? (
              <Skeleton rows={2} height={120} />
            ) : boardTasks.length === 0 && !boardFilters.search && !boardFilters.priority ? (
              <div className="card">
                <EmptyState icon="board" title="No tasks yet" text="Create the first task for this project."
                  action={<button className="btn btn-primary" onClick={() => setModal("new-task")}><Icon name="plus" /> Create the first task</button>} />
              </div>
            ) : (
              <>
                <p className="hint board-hint">
                  <Icon name="grip" /> Drag cards between columns to change their status. Locked cards can only be moved by their creator or assignee.
                </p>
                <KanbanBoard tasks={boardTasks} onMove={handleMove} />
              </>
            )
          ) : (
            <div className="card">
              <TaskFilters filters={list.filters} onChange={list.setFilter} />
              {list.loading && <Skeleton rows={4} height={48} />}
              <ErrorMessage message={list.error} onRetry={list.reload} />
              {!list.loading && !list.error && list.result?.items.length === 0 && (
                <EmptyState icon="tasks" title={list.hasActiveFilters ? "No tasks match these filters" : "No tasks yet"} />
              )}
              {!list.loading && !list.error && list.result?.items.length > 0 && (
                <>
                  <TaskTable tasks={list.result.items} showProject={false} />
                  <Pagination page={list.result.page} totalPages={list.result.total_pages} total={list.result.total} onChange={list.setPage} />
                </>
              )}
            </div>
          )}
        </section>

        {/* ---------------- Members + Documents (right column) ---------------- */}
        <div className="project-side">
          <MembersPanel project={project} members={members} onChanged={refreshAll} />
          <DocumentsPanel project={project} />
        </div>
      </div>

      {modal === "edit-project" && (
        <Modal title="Edit project" onClose={() => setModal(null)}>
          <ProjectForm initial={project} onSubmit={handleUpdateProject} onCancel={() => setModal(null)} />
        </Modal>
      )}
      {modal === "new-task" && (
        <Modal title="New task" onClose={() => setModal(null)}>
          <TaskForm members={members} onSubmit={handleCreateTask} onCancel={() => setModal(null)} />
        </Modal>
      )}
    </>
  );
}

/* Members list. Only the owner sees the "add" form and "remove" buttons. */
function MembersPanel({ project, members, onChanged }) {
  const { toast, confirm } = useFeedback();
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleAdd(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const member = await membersApi.add(project.id, email.trim());
      setEmail("");
      toast.success(`${member.name} added to the project`);
      onChanged();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleRemove(member) {
    const ok = await confirm({
      title: `Remove ${member.name}?`,
      message: "They will lose access to this project, and their tasks here will become unassigned.",
      confirmText: "Remove member",
      danger: true,
    });
    if (!ok) return;
    try {
      await membersApi.remove(project.id, member.user_id);
      toast.success(`${member.name} removed`);
      onChanged();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  }

  return (
    <aside className="card members">
      <div className="card-head">
        <h2>
          <Icon name="users" /> Members ({members.length})
        </h2>
      </div>
      <ul className="member-list">
        {members.map((member) => (
          <li key={member.user_id}>
            <Avatar name={member.name} size={34} />
            <div className="member-info">
              <strong>
                {member.name}
                {member.is_owner && <span className="badge badge-owner">Owner</span>}
              </strong>
              <span className="muted small">{member.email}</span>
            </div>
            {project.is_owner && !member.is_owner && (
              <button className="icon-btn danger" onClick={() => handleRemove(member)} title={`Remove ${member.name}`} aria-label={`Remove ${member.name}`}>
                <Icon name="trash" />
              </button>
            )}
          </li>
        ))}
      </ul>

      {project.is_owner ? (
        <form className="add-member" onSubmit={handleAdd}>
          <label className="small strong" htmlFor="member-email">
            Invite a teammate
          </label>
          <div className="add-member-row">
            <input id="member-email" type="email" placeholder="teammate@example.com" value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setError(""); // the old error disappears as soon as the email is changed
              }}
              required aria-label="Member email" />
            <button className="btn btn-primary" disabled={busy}>
              {busy ? "Adding..." : "Add"}
            </button>
          </div>
          {error && <span className="field-error">{error}</span>}
          <span className="hint">The person must already have an account.</span>
        </form>
      ) : (
        <p className="hint">Only the project owner can add or remove members.</p>
      )}
    </aside>
  );
}
