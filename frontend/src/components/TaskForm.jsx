/*
 * Form to create OR edit a task.
 *   members  -> project members, shown in the "Assignee" dropdown
 *               (the backend only accepts members as assignees)
 *   initial  -> existing task when editing
 */
import { useState } from "react";
import { getErrorMessage, PRIORITIES, todayISO } from "../utils/helpers";
import { ErrorMessage } from "./ui";

export default function TaskForm({ initial, members = [], onSubmit, onCancel }) {
  const [form, setForm] = useState({
    title: initial?.title || "",
    description: initial?.description || "",
    assignee_id: initial?.assignee?.id ? String(initial.assignee.id) : "",
    priority: initial?.priority || "Medium",
    due_date: initial?.due_date || "",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // New dates can't be in the past - but an OLD task may already have a
  // past due date, and the form must still be savable without changing it.
  const today = todayISO();
  const minDate = initial?.due_date && initial.due_date < today ? initial.due_date : today;

  // One change handler for every field: uses the input's "name" attribute
  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (form.title.trim().length < 2) {
      setError("Title must be at least 2 characters");
      return;
    }
    // Due date is required (also checked by the backend).
    // Old tasks created before this rule may have none - they must pick one now.
    if (!form.due_date) {
      setError("Please choose a due date");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await onSubmit({
        title: form.title.trim(),
        description: form.description.trim(),
        assignee_id: form.assignee_id ? Number(form.assignee_id) : null, // "" -> unassigned
        priority: form.priority,
        due_date: form.due_date,
      });
    } catch (err) {
      setError(getErrorMessage(err));
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="form">
      <ErrorMessage message={error} />
      <label>
        Title *
        <input name="title" value={form.title} onChange={handleChange} maxLength={200} autoFocus required />
      </label>
      <label>
        Description
        <textarea name="description" value={form.description} onChange={handleChange} rows={4} maxLength={5000} />
        <span className="hint">A description and an assignee are required before a task can be completed.</span>
      </label>
      <div className="form-row">
        <label>
          Assignee
          <select name="assignee_id" value={form.assignee_id} onChange={handleChange}>
            <option value="">Unassigned</option>
            {members.map((m) => (
              <option key={m.user_id} value={m.user_id}>
                {m.name} ({m.email})
              </option>
            ))}
          </select>
        </label>
        <label>
          Priority
          <select name="priority" value={form.priority} onChange={handleChange}>
            {PRIORITIES.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
        </label>
        <label>
          Due date *
          <input type="date" name="due_date" value={form.due_date} min={minDate} onChange={handleChange} required />
        </label>
      </div>
      <div className="form-actions">
        <button type="button" className="btn" onClick={onCancel}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? "Saving..." : initial ? "Save changes" : "Create task"}
        </button>
      </div>
    </form>
  );
}
