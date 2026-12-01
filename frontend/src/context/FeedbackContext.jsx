/*
 * App-wide feedback: TOASTS (small messages in the corner) and a
 * CONFIRM dialog that replaces the browser's ugly window.confirm().
 *
 *   const { toast, confirm } = useFeedback();
 *   toast.success("Task created");
 *   toast.error("Something went wrong");
 *   if (await confirm({ title: "Delete task?", message: "...", danger: true })) { ... }
 *
 * confirm() returns a Promise that resolves to true / false when the user
 * clicks a button - so it reads like normal code with "await".
 */
import { createContext, useCallback, useContext, useMemo, useRef, useState } from "react";
import Icon from "../components/Icon";

const FeedbackContext = createContext(null);

export function FeedbackProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const [dialog, setDialog] = useState(null); // {title, message, confirmText, danger}
  const resolver = useRef(null);

  const removeToast = useCallback((id) => setToasts((list) => list.filter((t) => t.id !== id)), []);

  const show = useCallback(
    (type, message) => {
      const id = Date.now() + Math.random();
      setToasts((list) => [...list, { id, type, message }]);
      setTimeout(() => removeToast(id), type === "error" ? 6000 : 3500);
    },
    [removeToast]
  );

  const toast = useMemo(
    () => ({ success: (m) => show("success", m), error: (m) => show("error", m), info: (m) => show("info", m) }),
    [show]
  );

  const confirm = useCallback((options) => {
    setDialog(options);
    return new Promise((resolve) => {
      resolver.current = resolve;
    });
  }, []);

  function closeDialog(answer) {
    resolver.current?.(answer);
    resolver.current = null;
    setDialog(null);
  }

  const value = useMemo(() => ({ toast, confirm }), [toast, confirm]);

  return (
    <FeedbackContext.Provider value={value}>
      {children}

      {/* Toasts */}
      <div className="toasts" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.type}`} role="status">
            <Icon name={t.type === "error" ? "alert" : "checkCircle"} />
            <span>{t.message}</span>
            <button className="icon-btn" onClick={() => removeToast(t.id)} aria-label="Dismiss">
              <Icon name="x" />
            </button>
          </div>
        ))}
      </div>

      {/* Confirm dialog */}
      {dialog && (
        <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && closeDialog(false)}>
          <div className="modal modal-small" role="alertdialog" aria-modal="true" aria-label={dialog.title}>
            <div className={`dialog-icon ${dialog.danger ? "danger" : ""}`}>
              <Icon name={dialog.danger ? "trash" : "alert"} />
            </div>
            <h2>{dialog.title}</h2>
            {dialog.message && <p className="muted">{dialog.message}</p>}
            <div className="form-actions">
              <button className="btn" onClick={() => closeDialog(false)} autoFocus>
                Cancel
              </button>
              <button className={`btn ${dialog.danger ? "btn-danger-solid" : "btn-primary"}`} onClick={() => closeDialog(true)}>
                {dialog.confirmText || "Confirm"}
              </button>
            </div>
          </div>
        </div>
      )}
    </FeedbackContext.Provider>
  );
}

export function useFeedback() {
  const context = useContext(FeedbackContext);
  if (!context) throw new Error("useFeedback must be used inside <FeedbackProvider>");
  return context;
}
