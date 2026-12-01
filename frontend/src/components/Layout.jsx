/*
 * The frame around every logged-in page:
 *   desktop -> fixed sidebar on the left + page content on the right
 *   mobile  -> top bar with a menu button that slides the sidebar in
 */
import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useFeedback } from "../context/FeedbackContext";
import useTheme from "../hooks/useTheme";
import Avatar from "./Avatar";
import Icon from "./Icon";

const LINKS = [
  { to: "/", label: "Dashboard", icon: "dashboard", end: true },
  { to: "/projects", label: "Projects", icon: "folder" },
  { to: "/tasks", label: "Tasks", icon: "tasks" },
  { to: "/notifications", label: "Notifications", icon: "bell" },
];

export function Logo() {
  return (
    <span className="logo">
      <span className="logo-mark">
        <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true">
          <rect width="32" height="32" rx="8" fill="currentColor" />
          <path d="M9 22l7-13 7 13M12 17h8" stroke="white" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
      <span className="logo-text">
        ARTH <b>PM</b>
      </span>
    </span>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();
  const { confirm } = useFeedback();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  async function handleLogout() {
    const ok = await confirm({ title: "Log out?", message: "You will need to log in again to continue.", confirmText: "Logout" });
    if (!ok) return;
    await logout();
    navigate("/login");
  }

  return (
    <div className="app-shell">
      {/* ---------- Sidebar ---------- */}
      <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
        <div className="sidebar-top">
          <NavLink to="/" className="brand" onClick={() => setMenuOpen(false)}>
            <Logo />
          </NavLink>
          <button className="icon-btn sidebar-close" onClick={() => setMenuOpen(false)} aria-label="Close menu">
            <Icon name="x" />
          </button>
        </div>

        <nav className="side-nav" onClick={() => setMenuOpen(false)}>
          <span className="side-label">Workspace</span>
          {LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end}>
              <Icon name={link.icon} />
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <button className="side-action" onClick={toggleTheme}>
            <Icon name={theme === "dark" ? "sun" : "moon"} />
            {theme === "dark" ? "Light mode" : "Dark mode"}
          </button>
          <div className="user-card">
            <Avatar name={user?.name} size={34} />
            <div className="user-card-text">
              <strong>{user?.name}</strong>
              <span>{user?.email}</span>
            </div>
            <button className="icon-btn" onClick={handleLogout} title="Logout" aria-label="Logout">
              <Icon name="logout" />
            </button>
          </div>
        </div>
      </aside>
      {menuOpen && <div className="sidebar-overlay" onClick={() => setMenuOpen(false)} />}

      {/* ---------- Main ---------- */}
      <div className="main">
        <header className="topbar">
          <button className="icon-btn" onClick={() => setMenuOpen(true)} aria-label="Open menu">
            <Icon name="menu" />
          </button>
          <Logo />
          <Avatar name={user?.name} size={30} />
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
