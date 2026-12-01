/*
 * All tasks from all my projects - search, filters, sorting, pagination.
 * /tasks?assigned_to_me=true opens it with "Only my tasks" ticked.
 */
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { projectsApi, tasksApi } from "../api/endpoints";
import TaskFilters from "../components/TaskFilters";
import TaskTable from "../components/TaskTable";
import { EmptyState, ErrorMessage, Pagination, Skeleton } from "../components/ui";
import useTaskList from "../hooks/useTaskList";

export default function TasksPage() {
  const [searchParams] = useSearchParams();
  const list = useTaskList(tasksApi.list, {
    project_id: "",
    assigned_to_me: searchParams.get("assigned_to_me") === "true",
  });
  const [projects, setProjects] = useState([]);

  // Projects for the "project" filter dropdown
  useEffect(() => {
    projectsApi
      .list({ limit: 100 })
      .then((data) => setProjects(data.items))
      .catch(() => setProjects([])); // the filter is optional - ignore errors
  }, []);

  const { result, loading, error } = list;

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Tasks</h1>
          <p className="muted">Every task across your projects. Search, filter and sort.</p>
        </div>
      </div>

      <div className="card">
        <TaskFilters filters={list.filters} onChange={list.setFilter}>
          <select value={list.filters.project_id} onChange={(e) => list.setFilter("project_id", e.target.value)} aria-label="Project">
            <option value="">All projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <label className="toggle">
            <input
              type="checkbox"
              checked={list.filters.assigned_to_me}
              onChange={(e) => list.setFilter("assigned_to_me", e.target.checked)}
            />
            <span className="toggle-track" />
            Only my tasks
          </label>
        </TaskFilters>

        {loading && <Skeleton rows={5} height={48} />}
        <ErrorMessage message={error} onRetry={list.reload} />

        {!loading && !error && result?.items.length === 0 && (
          <EmptyState
            icon="tasks"
            title={list.hasActiveFilters ? "No tasks match these filters" : "No tasks yet"}
            text={list.hasActiveFilters ? "Try clearing some filters." : "Open a project to create its first task."}
          />
        )}

        {!loading && !error && result?.items.length > 0 && (
          <>
            <TaskTable tasks={result.items} />
            <Pagination page={result.page} totalPages={result.total_pages} total={result.total} onChange={list.setPage} />
          </>
        )}
      </div>
    </>
  );
}
