/*
 * Form to create OR edit a project (same fields for both).
 *   initial  -> existing project when editing, nothing when creating
 *   onSubmit -> async function that calls the API; may throw an error
 */
import { useState } from "react";
import { getErrorMessage } from "../utils/helpers";
import { ErrorMessage } from "./ui";

export default function ProjectForm({ initial, onSubmit, onCancel }) {
  const [name, setName] = useState(initial?.name || "");
  const [description, setDescription] = useState(initial?.description || "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault(); // stop the browser from reloading the page
    if (name.trim().length < 2) {
      setError("Project name must be at least 2 characters");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await onSubmit({ name: name.trim(), description: description.trim() });
    } catch (err) {
      setError(getErrorMessage(err));
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="form">
      <ErrorMessage message={error} />
      <label>
        Project name *
        <input value={name} onChange={(e) => setName(e.target.value)} maxLength={150} autoFocus required />
      </label>
      <label>
        Description
        <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} maxLength={2000} />
      </label>
      <div className="form-actions">
        <button type="button" className="btn" onClick={onCancel}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? "Saving..." : initial ? "Save changes" : "Create project"}
        </button>
      </div>
    </form>
  );
}
