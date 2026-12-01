/*
 * Projects list: search + pagination + "New project" popup.
 */
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { projectsApi } from "../api/endpoints";
import ProjectForm from "../components/ProjectForm";
import { EmptyState, ErrorMessage, Loader, Modal, Pagination } from "../components/ui";
import useDebounce from "../hooks/useDebounce";
import { cleanParams, formatDate, getErrorMessage } from "../utils/helpers";

const PAGE_SIZE = 9;

export default function ProjectsPage() {
  const navigate = useNavigate();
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
    navigate(`/projects/${project.id}`);
  }

  return (
    <>
      <div className="page-header">
        <h1>Projects</h1>
        <button className="btn btn-primary" onClick={() => setShowCreate(true)}>
          + New project
        </button>
      </div>

      <div className="filters">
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

      {loading && <Loader />}
      <ErrorMessage message={error} onRetry={load} />

      {!loading && !error && result?.items.length === 0 && (
        <EmptyState
          title={debouncedSearch ? "No projects match your search" : "No projects yet"}
          text={debouncedSearch ? "Try a different name." : "Create your first project to start adding tasks."}
          action={!debouncedSearch && (
            <button className="btn btn-primary" onClick={() => setShowCreate(true)}>
              + New project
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
                  <h3>{project.name}</h3>
                  {project.is_owner && <span className="badge badge-owner">Owner</span>}
                </div>
                <p className="muted clamp">{project.description || "No description"}</p>
                <div className="project-meta">
                  <span>👥 {project.member_count} members</span>
                  <span>📋 {project.task_count} tasks</span>
                </div>
                <span className="muted small">Created {formatDate(project.created_at)} · by {project.owner.name}</span>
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
