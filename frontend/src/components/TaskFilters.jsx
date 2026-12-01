/*
 * Search box + status / priority / sort dropdowns.
 * The parent page owns the values; this component only shows them
 * and reports changes through onChange(field, value).
 *   hideStatus -> the Kanban board shows statuses as columns, so no status filter
 */
import { PRIORITIES, STATUSES } from "../utils/helpers";
import Icon from "./Icon";

export default function TaskFilters({ filters, onChange, hideStatus = false, hideSort = false, children }) {
  return (
    <div className="filters">
      <div className="search-box">
        <Icon name="search" />
        <input
          type="search"
          placeholder="Search tasks..."
          value={filters.search}
          onChange={(e) => onChange("search", e.target.value)}
          aria-label="Search tasks"
        />
      </div>
      {!hideStatus && (
        <select value={filters.status} onChange={(e) => onChange("status", e.target.value)} aria-label="Status">
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      )}
      <select value={filters.priority} onChange={(e) => onChange("priority", e.target.value)} aria-label="Priority">
        <option value="">All priorities</option>
        {PRIORITIES.map((p) => (
          <option key={p}>{p}</option>
        ))}
      </select>
      {!hideSort && (
        <select value={filters.sort} onChange={(e) => onChange("sort", e.target.value)} aria-label="Sort">
          <option value="created_at:desc">Newest first</option>
          <option value="created_at:asc">Oldest first</option>
          <option value="due_date:asc">Due date (soonest)</option>
          <option value="priority:desc">Priority (high first)</option>
          <option value="title:asc">Title A-Z</option>
        </select>
      )}
      {children /* extra filters a page may add */}
    </div>
  );
}
