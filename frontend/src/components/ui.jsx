/*
 * Small reusable UI pieces used on many pages.
 * Keeping them here means every page shows loading / errors / empty
 * lists in the SAME way.
 */

export function Loader({ text = "Loading..." }) {
  return (
    <div className="loader" role="status">
      <span className="spinner" aria-hidden="true" />
      {text}
    </div>
  );
}

export function ErrorMessage({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="alert alert-error" role="alert">
      <span>{message}</span>
      {onRetry && (
        <button className="btn btn-small" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

export function SuccessMessage({ message }) {
  if (!message) return null;
  return (
    <div className="alert alert-success" role="status">
      {message}
    </div>
  );
}

export function EmptyState({ title, text, action }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {text && <p>{text}</p>}
      {action}
    </div>
  );
}

/** "Todo" -> grey, "In Progress" -> blue, "Completed" -> green */
export function StatusBadge({ status }) {
  const css = { Todo: "badge-todo", "In Progress": "badge-progress", Completed: "badge-done" }[status];
  return <span className={`badge ${css}`}>{status}</span>;
}

export function PriorityBadge({ priority }) {
  return <span className={`badge badge-${priority?.toLowerCase()}`}>{priority}</span>;
}

/** Previous / Next buttons + "Page 2 of 5 (42 items)" */
export function Pagination({ page, totalPages, total, onChange }) {
  if (!totalPages || totalPages <= 1) {
    return total ? <p className="muted small">{total} item{total === 1 ? "" : "s"}</p> : null;
  }
  return (
    <nav className="pagination" aria-label="Pagination">
      <button className="btn btn-small" disabled={page <= 1} onClick={() => onChange(page - 1)}>
        ← Previous
      </button>
      <span className="muted small">
        Page {page} of {totalPages} ({total} items)
      </span>
      <button className="btn btn-small" disabled={page >= totalPages} onClick={() => onChange(page + 1)}>
        Next →
      </button>
    </nav>
  );
}

/** A simple popup window. Closes on the ✕ button or a click on the dark background. */
export function Modal({ title, onClose, children }) {
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-header">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
