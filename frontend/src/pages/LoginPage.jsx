import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import Icon from "../components/Icon";
import { ErrorMessage } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../utils/helpers";

export default function LoginPage() {
  const { login, isLoggedIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Already logged in? Go straight to the app.
  if (isLoggedIn) return <Navigate to="/" replace />;

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      await login(email, password);
      // go back to the page they originally wanted (or the dashboard)
      navigate(location.state?.from || "/", { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
      setLoading(false);
    }
  }

  return (
    <AuthShell>
      <form className="auth-card form" onSubmit={handleSubmit}>
        <div>
          <h1>Welcome back</h1>
          <p className="muted">Log in to manage your projects and tasks.</p>
        </div>
        <ErrorMessage message={error} />
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            autoComplete="email"
            required
            autoFocus
          />
        </label>
        <label>
          Password
          <div className="input-with-button">
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Your password"
              autoComplete="current-password"
              required
            />
            <button type="button" className="input-button" onClick={() => setShowPassword(!showPassword)}>
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
        </label>
        <button className="btn btn-primary btn-block btn-large" disabled={loading}>
          {loading ? <span className="spinner spinner-light" /> : <Icon name="arrowRight" />}
          {loading ? "Logging in..." : "Log in"}
        </button>
        <p className="muted small center">
          No account? <Link to="/register">Create one</Link>
        </p>
        <div className="demo-hint">
          <strong>Demo accounts</strong> (after <code>python -m app.seed</code>): alice@demo.com · bob@demo.com ·
          carol@demo.com — password <code>Password123</code>
        </div>
      </form>
    </AuthShell>
  );
}
