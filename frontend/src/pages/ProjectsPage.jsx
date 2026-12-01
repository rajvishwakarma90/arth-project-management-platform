/*
 * Projects list: search + pagination + "New project" popup.
 */
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { projectsApi } from "../api/endpoints";
import { AvatarStack } from "../components/Avatar";
import Icon from "../components/Icon";
import ProjectForm from "../components/ProjectForm";
import { EmptyState, ErrorMessage, Modal, Pagination, ProgressBar, Skeleton } from "../components/ui";
import { useFeedback } from "../context/FeedbackContext";
import useDebounce from "../hooks/useDebounce";
import { cleanParams, formatDate, getErrorMessage } from "../utils/helpers";

const PAGE_SIZE = 9;

export default function ProjectsPage() {
  const navigate = useNavigate();
  const { toast } = useFeedback();
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null); // {items, total, page, total_pages}
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setResult(await projectsApi.list(cleanParams({ search: debouncedSearch, page, limit: PAGE_SIZE })));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, page]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleCreate(data) {
    const project = await projectsApi.create(data);
    toast.success(`Project "${project.name}" created`);
    navigate(`/projects/${project.id}`);
  }

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Projects</h1>
          <p className="muted">All projects you own or are a member of.</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowCreate(true)}>
          <Icon name="plus" /> New project
        </button>
      </div>

      <div className="filters">
        <div className="search-box">
          <Icon name="search" />
          <input
            type="search"
            placeholder="Search projects by name..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1); // new search -> back to page 1
            }}
            aria-label="Search projects"
          />
        </div>
      </div>

      {loading && <Skeleton rows={3} height={150} />}
      <ErrorMessage message={error} onRetry={load} />

      {!loading && !error && result?.items.length === 0 && (
        <EmptyState
          icon="folder"
          title={debouncedSearch ? "No projects match your search" : "No projects yet"}
          text={debouncedSearch ? "Try a different name." : "Create your first project to start adding tasks."}
          action={!debouncedSearch && (
            <button className="btn btn-primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" /> New project
            </button>
          )}
        />
      )}

      {!loading && !error && result?.items.length > 0 && (
        <>
          <div className="project-grid">
            {result.items.map((project) => (
              <Link to={`/projects/${project.id}`} key={project.id} className="project-card">
                <div className="project-card-top">
                  <span className="project-icon">{project.name[0]?.toUpperCase()}</span>
                  {project.is_owner ? (
                    <span className="badge badge-owner">Owner</span>
                  ) : (
                    <span className="badge badge-member">Member</span>
                  )}
                </div>
                <h3>{project.name}</h3>
                <p className="muted clamp">{project.description || "No description"}</p>
                <ProgressBar value={project.completed_task_count} total={project.task_count} />
                <div className="project-card-foot">
                  <AvatarStack users={project.members_preview} max={4} size={26} />
                  <span className="muted small">
                    <Icon name="tasks" /> {project.task_count} tasks
                  </span>
                </div>
                <span className="muted tiny">
                  Created {formatDate(project.created_at)} by {project.owner.name}
                </span>
              </Link>
            ))}
          </div>
          <Pagination page={result.page} totalPages={result.total_pages} total={result.total} onChange={setPage} />
        </>
      )}

      {showCreate && (
        <Modal title="New project" onClose={() => setShowCreate(false)}>
          <ProjectForm onSubmit={handleCreate} onCancel={() => setShowCreate(false)} />
        </Modal>
      )}
    </>
  );
}
