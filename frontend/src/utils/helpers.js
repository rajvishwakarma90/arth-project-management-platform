/*
 * Small helper functions used by many pages.
 */

export const STATUSES = ["Todo", "In Progress", "Completed"];
export const PRIORITIES = ["Low", "Medium", "High"];

/**
 * Turn any Axios error into ONE readable sentence for the user.
 * Our backend always sends {success:false, message, errors}.
 */
export function getErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  if (!error?.response) {
    return "Cannot reach the server. Please check that the backend is running.";
  }
  const { message, errors } = error.response.data || {};
  // For validation errors, show the first field problem, e.g. "password: ..."
  if (Array.isArray(errors) && errors.length > 0) {
    const first = errors[0];
    return `${first.field}: ${first.message}`;
  }
  return message || fallback;
}

/** Field-level errors from a 422 response -> { email: "msg", password: "msg" } */
export function getFieldErrors(error) {
  const errors = error?.response?.data?.errors;
  if (!Array.isArray(errors)) return {};
  return Object.fromEntries(errors.map((e) => [e.field, e.message]));
}

/** "2026-12-01T10:00:00Z" -> "1 Dec 2026" */
export function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

/** "2026-12-01T15:10:00Z" -> "1 Dec 2026, 8:40 pm" (in the user's own timezone, 12-hour clock) */
export function formatDateTime(value) {
  if (!value) return "-";
  const date = new Date(value);
  return date.toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",   // "8", not "08"
    minute: "2-digit",
    hour12: true,      // 8:40 pm instead of 20:40
  });
}

/** Today's date as "YYYY-MM-DD" (for <input type="date" min=...>) */
export function todayISO() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;
  return new Date(now - offset).toISOString().slice(0, 10);
}

/** Remove empty values so we don't send ?status=&priority= to the API */
export function cleanParams(params) {
  return Object.fromEntries(
    Object.entries(params).filter(([, value]) => value !== "" && value !== null && value !== undefined && value !== false)
  );
}
