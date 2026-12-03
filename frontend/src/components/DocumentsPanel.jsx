/*
 * "Documents" card on the project page: links to the project's SOP, SOW
 * and other files (for example Google Drive links).
 *
 *   every member -> sees the list and can open the links
 *   the owner    -> also sees the "Add document" form and the bin icons
 * (The backend checks the same rules with PBAC: document:view / document:manage.)
 */
import { useCallback, useEffect, useState } from "react";
import { documentsApi } from "../api/endpoints";
import { useFeedback } from "../context/FeedbackContext";
import { formatDate, getErrorMessage } from "../utils/helpers";
import Icon from "./Icon";
import { ErrorMessage } from "./ui";

const TYPES = ["SOP", "SOW", "Other"];
const TYPE_HINT = { SOP: "How the work is done", SOW: "What is delivered", Other: "Any other file" };
const EMPTY_FORM = { title: "", url: "", doc_type: "SOW" };

// Same rule as the backend: only real https:// links (blocks "javascript:..." links)
function isHttpsLink(text) {
  try {
    const url = new URL(text.trim());
    return url.protocol === "https:" && Boolean(url.hostname) && !text.trim().includes(" ");
  } catch {
    return false; // not a URL at all
  }
}

export default function DocumentsPanel({ project }) {
  const { toast, confirm } = useFeedback();
  const [documents, setDocuments] = useState([]);
  const [loadError, setLoadError] = useState("");
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoadError("");
    try {
      setDocuments(await documentsApi.list(project.id));
    } catch (err) {
      setLoadError(getErrorMessage(err));
    }
  }, [project.id]);

  useEffect(() => {
    load();
  }, [load]);

  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
    setFormError(""); // old error disappears while typing
  }

  async function handleAdd(event) {
    event.preventDefault();
    if (form.title.trim().length < 2) {
      setFormError("Title must be at least 2 characters");
      return;
    }
    if (!isHttpsLink(form.url)) {
      setFormError("Link must be a valid https:// URL");
      return;
    }
    setBusy(true);
    try {
      await documentsApi.add(project.id, { title: form.title.trim(), url: form.url.trim(), doc_type: form.doc_type });
      setForm(EMPTY_FORM);
      toast.success("Document added");
      load();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleRemove(doc) {
    const ok = await confirm({
      title: `Remove "${doc.title}"?`,
      message: "Only the link is removed from this project. The file itself (e.g. in Google Drive) is not deleted.",
      confirmText: "Remove link",
      danger: true,
    });
    if (!ok) return;
    try {
      await documentsApi.remove(project.id, doc.id);
      toast.success("Document removed");
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  }

  return (
    <section className="card documents">
      <div className="card-head">
        <h2>
          <Icon name="file" /> Documents ({documents.length})
        </h2>
      </div>

      <ErrorMessage message={loadError} onRetry={load} />

      {!loadError && documents.length === 0 && (
        <p className="hint">
          {project.is_owner ? "Add links to the project's SOP, SOW or other files." : "No documents yet."}
        </p>
      )}

      <ul className="doc-list">
        {documents.map((doc) => (
          <li key={doc.id}>
            <span className={`doc-type doc-${doc.doc_type.toLowerCase()}`} title={TYPE_HINT[doc.doc_type]}>
              {doc.doc_type}
            </span>
            <div className="doc-info">
              {/* target=_blank opens a new tab; rel="noopener noreferrer" stops that
                  tab from controlling our page (a known security problem with _blank) */}
              <a href={doc.url} target="_blank" rel="noopener noreferrer" className="doc-link">
                {doc.title} <Icon name="externalLink" />
              </a>
              <span className="muted small">
                {doc.added_by ? `Added by ${doc.added_by.name}` : "Added"} · {formatDate(doc.created_at)}
              </span>
            </div>
            {project.is_owner && (
              <button className="icon-btn danger" onClick={() => handleRemove(doc)}
                title={`Remove ${doc.title}`} aria-label={`Remove ${doc.title}`}>
                <Icon name="trash" />
              </button>
            )}
          </li>
        ))}
      </ul>

      {project.is_owner && (
        <form className="add-doc" onSubmit={handleAdd} noValidate>
          <span className="small strong">Add a document link</span>
          <input name="title" placeholder="Title, e.g. Website SOW" value={form.title} onChange={handleChange}
            maxLength={200} aria-label="Document title" />
          <input name="url" type="url" placeholder="https://drive.google.com/..." value={form.url} onChange={handleChange}
            maxLength={2000} aria-label="Document link" />
          <div className="add-doc-row">
            <select name="doc_type" value={form.doc_type} onChange={handleChange} aria-label="Document type">
              {TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            <button className="btn btn-primary" disabled={busy}>
              {busy ? "Adding..." : "Add"}
            </button>
          </div>
          {formError && <span className="field-error">{formError}</span>}
          <span className="hint">Who can open the file is still decided by its own sharing settings (e.g. Google Drive).</span>
        </form>
      )}
    </section>
  );
}
