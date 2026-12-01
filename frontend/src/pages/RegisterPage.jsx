import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ErrorMessage } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage, getFieldErrors } from "../utils/helpers";

export default function RegisterPage() {
  const { register, isLoggedIn } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [fieldErrors, setFieldErrors] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  if (isLoggedIn) return <Navigate to="/" replace />;

  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  // Same rules as the backend - checked here first for instant feedback
  function validate() {
    const errors = {};
    if (form.name.trim().length < 2) errors.name = "Name must be at least 2 characters";
    if (form.password.length < 8) errors.password = "Password must be at least 8 characters";
    else if (!/[A-Za-z]/.test(form.password) || !/\d/.test(form.password))
      errors.password = "Password must contain at least one letter and one number";
    if (form.password !== form.confirm) errors.confirm = "Passwords do not match";
    return errors;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const errors = validate();
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setLoading(true);
    setError("");
    try {
      await register(form.name.trim(), form.email, form.password);
      navigate("/", { replace: true });
    } catch (err) {
      setFieldErrors(getFieldErrors(err)); // e.g. {email: "..."} from the API
      setError(getErrorMessage(err));
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <form className="auth-card form" onSubmit={handleSubmit} noValidate>
        <h1>
          Create <span>account</span>
        </h1>
        <ErrorMessage message={error} />
        <label>
          Full name
          <input name="name" value={form.name} onChange={handleChange} autoComplete="name" autoFocus />
          {fieldErrors.name && <span className="field-error">{fieldErrors.name}</span>}
        </label>
        <label>
          Email
          <input type="email" name="email" value={form.email} onChange={handleChange} autoComplete="email" />
          {fieldErrors.email && <span className="field-error">{fieldErrors.email}</span>}
        </label>
        <label>
          Password
          <input type="password" name="password" value={form.password} onChange={handleChange} autoComplete="new-password" />
          <span className="hint">At least 8 characters, with a letter and a number.</span>
          {fieldErrors.password && <span className="field-error">{fieldErrors.password}</span>}
        </label>
        <label>
          Confirm password
          <input type="password" name="confirm" value={form.confirm} onChange={handleChange} autoComplete="new-password" />
          {fieldErrors.confirm && <span className="field-error">{fieldErrors.confirm}</span>}
        </label>
        <button className="btn btn-primary btn-block" disabled={loading}>
          {loading ? "Creating account..." : "Register"}
        </button>
        <p className="muted small center">
          Already registered? <Link to="/login">Log in</Link>
        </p>
      </form>
    </div>
  );
}
