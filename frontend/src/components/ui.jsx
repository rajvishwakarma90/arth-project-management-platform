/*
 * Small reusable UI pieces used on many pages.
 * Keeping them here means every page shows loading / errors / empty
 * lists in the SAME way.
 */
import Icon from "./Icon";

export function Loader({ text = "Loading..." }) {
  return (
    <div className="loader" role="status">
      <span className="spinner" aria-hidden="true" />
      {text}
    </div>
  );
}

/** Grey placeholder blocks shown while a list loads */
export function Skeleton({ rows = 4, height = 56 }) {
  return (
    <div className="skeleton-list" aria-hidden="true">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="skeleton" style={{ height }} />
      ))}
    </div>
  );
}

export function ErrorMessage({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="alert alert-error" role="alert">
      <Icon name="alert" />
      <span>{message}</span>
      {onRetry && (
        <button className="btn btn-small" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon = "folder", title, text, action }) {
  return (
    <div className="empty">
      <div className="empty-icon">
        <Icon name={icon} />
      </div>
      <h3>{title}</h3>
      {text && <p>{text}</p>}
      {action}
    </div>
  );
}

/** "Todo" -> grey, "In Progress" -> blue, "Completed" -> green */
export function StatusBadge({ status }) {
  const css = { Todo: "todo", "In Progress": "progress", Completed: "done" }[status];
  return (
    <span className={`badge badge-${css}`}>
      <i className="badge-dot" />
      {status}
    </span>
  );
}

export function PriorityBadge({ priority }) {
  return (
    <span className={`badge badge-${priority?.toLowerCase()}`}>
      <Icon name="flag" />
      {priority}
    </span>
  );
}

export function ProgressBar({ value, total }) {
  const percent = total ? Math.round((value / total) * 100) : 0;
  return (
    <div className="progress-wrap" title={`${value} of ${total} tasks completed`}>
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${percent}%` }} />
      </div>
      <span className="progress-label">{percent}%</span>
    </div>
  );
}

/** Previous / page numbers / Next */
export function Pagination({ page, totalPages, total, onChange }) {
  if (!totalPages || totalPages <= 1) {
    return total ? (
      <p className="muted small list-count">
        {total} item{total === 1 ? "" : "s"}
      </p>
    ) : null;
  }
  // show at most 5 page numbers around the current page
  const start = Math.max(1, Math.min(page - 2, totalPages - 4));
  const pages = Array.from({ length: Math.min(5, totalPages) }, (_, i) => start + i);

  return (
    <nav className="pagination" aria-label="Pagination">
      <span className="muted small">{total} items</span>
      <div className="pagination-buttons">
        <button className="btn btn-small" disabled={page <= 1} onClick={() => onChange(page - 1)} aria-label="Previous page">
          <Icon name="chevronLeft" />
        </button>
        {pages.map((p) => (
          <button
            key={p}
            className={`btn btn-small ${p === page ? "btn-primary" : ""}`}
            onClick={() => onChange(p)}
            aria-current={p === page ? "page" : undefined}
          >
            {p}
          </button>
        ))}
        <button className="btn btn-small" disabled={page >= totalPages} onClick={() => onChange(page + 1)} aria-label="Next page">
          <Icon name="chevronRight" />
        </button>
      </div>
    </nav>
  );
}

/** A popup window. Closes on the close (X) button, Escape key, or a click outside. */
export function Modal({ title, onClose, children }) {
  return (
    <div
      className="modal-backdrop"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
      onKeyDown={(e) => e.key === "Escape" && onClose()}
    >
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-header">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            <Icon name="x" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
