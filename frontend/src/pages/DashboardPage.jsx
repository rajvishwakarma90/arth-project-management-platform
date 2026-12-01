/*
 * Dashboard: summary numbers, charts, recent projects and my open tasks.
 * The three API calls run at the same time with Promise.all.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { dashboardApi, projectsApi, tasksApi } from "../api/endpoints";
import { AvatarStack } from "../components/Avatar";
import Icon from "../components/Icon";
import { EmptyState, ErrorMessage, PriorityBadge, ProgressBar, Skeleton, StatusBadge } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { formatDate, getErrorMessage } from "../utils/helpers";

function greeting() {
  const hour = new Date().getHours();
  return hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
}

function StatCard({ icon, label, value, note, tone }) {
  return (
    <div className="stat-card">
      <span className={`stat-icon tone-${tone}`}>
        <Icon name={icon} />
      </span>
      <div>
        <span className="stat-value">{value}</span>
        <span className="stat-label">{label}</span>
        {note && <span className="stat-note">{note}</span>}
      </div>
    </div>
  );
}

/* Donut chart drawn with SVG circles: each status is one arc. */
function StatusDonut({ data }) {
  const parts = [
    { label: "Todo", value: data.todo, color: "var(--c-todo)" },
    { label: "In Progress", value: data.in_progress, color: "var(--c-progress)" },
    { label: "Completed", value: data.completed, color: "var(--c-done)" },
  ];
  const total = parts.reduce((sum, p) => sum + p.value, 0);
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;

  return (
    <div className="donut-wrap">
      <svg viewBox="0 0 140 140" className="donut" role="img" aria-label="Tasks by status">
        <circle cx="70" cy="70" r={radius} fill="none" stroke="var(--border)" strokeWidth="16" />
        {total > 0 &&
          parts.map((p) => {
            const length = (p.value / total) * circumference;
            const circle = (
              <circle
                key={p.label}
                cx="70"
                cy="70"
                r={radius}
                fill="none"
                stroke={p.color}
                strokeWidth="16"
                strokeDasharray={`${length} ${circumference - length}`}
                strokeDashoffset={-offset}
                transform="rotate(-90 70 70)"
              />
            );
            offset += length;
            return circle;
          })}
        <text x="70" y="66" textAnchor="middle" className="donut-value">
          {total}
        </text>
        <text x="70" y="86" textAnchor="middle" className="donut-label">
          tasks
        </text>
      </svg>
      <ul className="legend-list">
        {parts.map((p) => (
          <li key={p.label}>
            <i style={{ background: p.color }} />
            <span>{p.label}</span>
            <strong>{p.value}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}

function PriorityBars({ data }) {
  const rows = [
    { label: "High", value: data.high, css: "high" },
    { label: "Medium", value: data.medium, css: "medium" },
    { label: "Low", value: data.low, css: "low" },
  ];
  const max = Math.max(1, ...rows.map((r) => r.value));
  return (
    <ul className="bar-list">
      {rows.map((r) => (
        <li key={r.label}>
          <span className="bar-name">{r.label}</span>
          <span className="bar-track">
            <span className={`bar-fill fill-${r.css}`} style={{ width: `${(r.value / max) * 100}%` }} />
          </span>
          <strong>{r.value}</strong>
        </li>
      ))}
    </ul>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [projects, setProjects] = useState([]);
  const [myTasks, setMyTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [statsData, projectData, taskData] = await Promise.all([
        dashboardApi.stats(),
        projectsApi.list({ limit: 4 }),
        tasksApi.list({ assigned_to_me: true, sort_by: "due_date", order: "asc", limit: 30 }),
      ]);
      setStats(statsData);
      setProjects(projectData.items);
      setMyTasks(taskData.items.filter((t) => t.status !== "Completed").slice(0, 6));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const firstName = user?.name?.split(" ")[0];
  const today = new Date().toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });

  return (
    <>
      <div className="page-header">
        <div>
          <p className="eyebrow">{today}</p>
          <h1>
            {greeting()}, {firstName} 👋
          </h1>
          <p className="muted">Hello, {user?.name}. Here is what is happening across your projects.</p>
        </div>
        <Link to="/projects" className="btn btn-primary">
          <Icon name="folder" /> View projects
        </Link>
      </div>

      {error && <ErrorMessage message={error} onRetry={load} />}
      {loading && <Skeleton rows={3} height={110} />}

      {!loading && stats && (
        <>
          <section className="stats-grid">
            <StatCard icon="folder" tone="indigo" label="Total projects" value={stats.total_projects}
              note={`${stats.active_projects} active · ${stats.owned_projects} owned`} />
            <StatCard icon="tasks" tone="sky" label="Total tasks" value={stats.total_tasks}
              note={`${stats.pending_tasks} pending`} />
            <StatCard icon="checkCircle" tone="green" label="Completed tasks" value={stats.completed_tasks}
              note={`${stats.completion_rate}% completion rate`} />
            <StatCard icon="clock" tone={stats.overdue_tasks ? "red" : "amber"} label="Overdue tasks" value={stats.overdue_tasks}
              note={`${stats.my_open_tasks} open tasks assigned to you`} />
          </section>

          <section className="dash-grid">
            <div className="card">
              <div className="card-head">
                <h2>Status overview</h2>
                <span className="muted small">Active projects: {stats.active_projects}</span>
              </div>
              <StatusDonut data={stats.tasks_by_status} />
            </div>
            <div className="card">
              <div className="card-head">
                <h2>Tasks by priority</h2>
              </div>
              <PriorityBars data={stats.tasks_by_priority} />
              <div className="completion">
                <span className="muted small">Overall completion</span>
                <ProgressBar value={stats.completed_tasks} total={stats.total_tasks} />
              </div>
            </div>
          </section>

          <section className="dash-grid">
            <div className="card">
              <div className="card-head">
                <h2>Recent projects</h2>
                <Link to="/projects" className="link-arrow">
                  All projects <Icon name="arrowRight" />
                </Link>
              </div>
              {projects.length === 0 ? (
                <EmptyState icon="folder" title="No projects yet" text="Create a project to get started."
                  action={<Link className="btn btn-primary" to="/projects">Create project</Link>} />
              ) : (
                <ul className="mini-projects">
                  {projects.map((p) => (
                    <li key={p.id}>
                      <Link to={`/projects/${p.id}`} className="mini-project">
                        <div className="mini-project-top">
                          <strong>{p.name}</strong>
                          <AvatarStack users={p.members_preview} max={3} size={22} />
                        </div>
                        <ProgressBar value={p.completed_task_count} total={p.task_count} />
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="card">
              <div className="card-head">
                <h2>My open tasks</h2>
                <Link to="/tasks?assigned_to_me=true" className="link-arrow">
                  View all <Icon name="arrowRight" />
                </Link>
              </div>
              {myTasks.length === 0 ? (
                <EmptyState icon="checkCircle" title="You're all caught up" text="No open tasks are assigned to you." />
              ) : (
                <ul className="mini-tasks">
                  {myTasks.map((t) => (
                    <li key={t.id}>
                      <Link to={`/tasks/${t.id}`} className="mini-task">
                        <div>
                          <strong>{t.title}</strong>
                          <span className="muted small">{t.project_name}</span>
                        </div>
                        <div className="mini-task-meta">
                          <StatusBadge status={t.status} />
                          <PriorityBadge priority={t.priority} />
                          <span className={`small ${t.is_overdue ? "overdue" : "muted"}`}>
                            {t.due_date ? formatDate(t.due_date) : "No due date"}
                          </span>
                        </div>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        </>
      )}
    </>
  );
}
