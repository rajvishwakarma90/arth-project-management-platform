import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import { ErrorMessage } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage, getFieldErrors } from "../utils/helpers";

/** 0-3 score for the password strength meter */
function passwordScore(password) {
  let score = 0;
  if (password.length >= 8) score++;
  if (/[A-Za-z]/.test(password) && /\d/.test(password)) score++;
  if (password.length >= 12 || /[^A-Za-z0-9]/.test(password)) score++;
  return score;
}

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
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errors.email = "Enter a valid email address";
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

  const score = passwordScore(form.password);
  const strength = ["Too weak", "Weak", "Good", "Strong"][score];

  return (
    <AuthShell>
      <form className="auth-card form" onSubmit={handleSubmit} noValidate>
        <div>
          <h1>Create your account</h1>
          <p className="muted">Start organising your team's work in a minute.</p>
        </div>
        <ErrorMessage message={error} />
        <label>
          Full name
          <input name="name" value={form.name} onChange={handleChange} placeholder="Rahul Sharma" autoComplete="name" autoFocus />
          {fieldErrors.name && <span className="field-error">{fieldErrors.name}</span>}
        </label>
        <label>
          Email
          <input type="email" name="email" value={form.email} onChange={handleChange} placeholder="you@example.com" autoComplete="email" />
          {fieldErrors.email && <span className="field-error">{fieldErrors.email}</span>}
        </label>
        <label>
          Password
          <input type="password" name="password" value={form.password} onChange={handleChange} autoComplete="new-password" />
          {form.password && (
            <span className={`strength strength-${score}`}>
              <span className="strength-bar">
                <i />
                <i />
                <i />
              </span>
              {strength}
            </span>
          )}
          <span className="hint">At least 8 characters, with a letter and a number.</span>
          {fieldErrors.password && <span className="field-error">{fieldErrors.password}</span>}
        </label>
        <label>
          Confirm password
          <input type="password" name="confirm" value={form.confirm} onChange={handleChange} autoComplete="new-password" />
          {fieldErrors.confirm && <span className="field-error">{fieldErrors.confirm}</span>}
        </label>
        <button className="btn btn-primary btn-block btn-large" disabled={loading}>
          {loading ? "Creating account..." : "Register"}
        </button>
        <p className="muted small center">
          Already registered? <Link to="/login">Log in</Link>
        </p>
      </form>
    </AuthShell>
  );
}
