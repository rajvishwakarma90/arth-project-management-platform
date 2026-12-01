/*
 * One project: details, its tasks (with filters) and its members.
 *
 * Buttons are shown only when the PBAC rules allow them
 * (project.is_owner from the API). The backend checks again anyway.
 */
import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { membersApi, projectsApi, tasksApi } from "../api/endpoints";
import ProjectForm from "../components/ProjectForm";
import TaskFilters from "../components/TaskFilters";
import TaskForm from "../components/TaskForm";
import TaskTable from "../components/TaskTable";
import { EmptyState, ErrorMessage, Loader, Modal, Pagination, SuccessMessage } from "../components/ui";
import useTaskList from "../hooks/useTaskList";
import { formatDate, getErrorMessage } from "../utils/helpers";

export default function ProjectDetailsPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [modal, setModal] = useState(null); // "edit-project" | "new-task" | null

  // ---- load project + members ----
  const loadProject = useCallback(async () => {
    setLoading(true);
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
    loadProject();
  }, [loadProject]);

  // ---- tasks of this project (filters + pagination) ----
  const fetchTasks = useCallback((params) => tasksApi.listForProject(projectId, params), [projectId]);
  const tasks = useTaskList(fetchTasks);

  function flash(message) {
    setNotice(message);
    setTimeout(() => setNotice(""), 3000);
  }

  // ---- actions ----
  async function handleUpdateProject(data) {
    setProject(await projectsApi.update(projectId, data));
    setModal(null);
    flash("Project updated");
  }

  async function handleDeleteProject() {
    if (!window.confirm(`Delete "${project.name}" and ALL its tasks? This cannot be undone.`)) return;
    try {
      await projectsApi.remove(projectId);
      navigate("/projects");
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function handleCreateTask(data) {
    await tasksApi.create(projectId, data);
    setModal(null);
    flash("Task created - the people involved will get an email");
    tasks.reload();
    loadProject(); // task count changed
  }

  if (loading && !project) return <Loader />;
  if (error && !project) return <ErrorMessage message={error} onRetry={loadProject} />;

  return (
    <>
      <div className="page-header">
        <div>
          <h1>{project.name}</h1>
          <p className="muted">
            Owner: {project.owner.name} · Created {formatDate(project.created_at)}
          </p>
        </div>
        <div className="actions">
          <button className="btn btn-primary" onClick={() => setModal("new-task")}>
            + New task
          </button>
          {project.is_owner && (
            <>
              <button className="btn" onClick={() => setModal("edit-project")}>
                Edit
              </button>
              <button className="btn btn-danger" onClick={handleDeleteProject}>
                Delete
              </button>
            </>
          )}
        </div>
      </div>

      <SuccessMessage message={notice} />
      <ErrorMessage message={error} />

      {project.description && <p className="card description">{project.description}</p>}

      <div className="two-columns">
        {/* ---------------- Tasks ---------------- */}
        <section className="card">
          <h2>Tasks ({project.task_count})</h2>
          <TaskFilters filters={tasks.filters} onChange={tasks.setFilter} />
          {tasks.loading && <Loader />}
          <ErrorMessage message={tasks.error} onRetry={tasks.reload} />
          {!tasks.loading && !tasks.error && tasks.result?.items.length === 0 && (
            <EmptyState
              title={tasks.hasActiveFilters ? "No tasks match these filters" : "No tasks yet"}
              action={!tasks.hasActiveFilters && (
                <button className="btn btn-primary" onClick={() => setModal("new-task")}>
                  + Create the first task
                </button>
              )}
            />
          )}
          {!tasks.loading && !tasks.error && tasks.result?.items.length > 0 && (
            <>
              <TaskTable tasks={tasks.result.items} showProject={false} />
              <Pagination
                page={tasks.result.page}
                totalPages={tasks.result.total_pages}
                total={tasks.result.total}
                onChange={tasks.setPage}
              />
            </>
          )}
        </section>

        {/* ---------------- Members ---------------- */}
        <MembersPanel
          project={project}
          members={members}
          onChanged={(message) => {
            flash(message);
            loadProject();
            tasks.reload(); // removing a member unassigns their tasks
          }}
        />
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
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleAdd(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await membersApi.add(project.id, email.trim());
      setEmail("");
      onChanged("Member added");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleRemove(member) {
    if (!window.confirm(`Remove ${member.name} from this project? Their tasks here will become unassigned.`)) return;
    setError("");
    try {
      await membersApi.remove(project.id, member.user_id);
      onChanged("Member removed");
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  return (
    <section className="card members">
      <h2>Members ({members.length})</h2>
      <ErrorMessage message={error} />
      <ul className="member-list">
        {members.map((member) => (
          <li key={member.user_id}>
            <div>
              <strong>{member.name}</strong>
              {member.is_owner && <span className="badge badge-owner">Owner</span>}
              <div className="muted small">{member.email}</div>
            </div>
            {project.is_owner && !member.is_owner && (
              <button className="btn btn-small btn-danger" onClick={() => handleRemove(member)}>
                Remove
              </button>
            )}
          </li>
        ))}
      </ul>

      {project.is_owner && (
        <form className="add-member" onSubmit={handleAdd}>
          <input
            type="email"
            placeholder="teammate@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            aria-label="Member email"
          />
          <button className="btn btn-primary" disabled={busy}>
            {busy ? "Adding..." : "Add"}
          </button>
        </form>
      )}
      {project.is_owner && <p className="hint">The person must already have an account.</p>}
    </section>
  );
}
