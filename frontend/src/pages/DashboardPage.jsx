/*
 * Dashboard: summary numbers + "my open tasks".
 * Both API calls run at the same time with Promise.all.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { dashboardApi, tasksApi } from "../api/endpoints";
import TaskTable from "../components/TaskTable";
import { EmptyState, ErrorMessage, Loader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../utils/helpers";

function StatCard({ label, value, tone = "" }) {
  return (
    <div className={`stat-card ${tone}`}>
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [myTasks, setMyTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [statsData, tasksData] = await Promise.all([
        dashboardApi.stats(),
        tasksApi.list({ assigned_to_me: true, sort_by: "due_date", order: "asc", limit: 5, status: "In Progress" }),
      ]);
      setStats(statsData);
      setMyTasks(tasksData.items);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <Loader />;
  if (error) return <ErrorMessage message={error} onRetry={load} />;

  const s = stats.tasks_by_status;
  const total = stats.total_tasks || 1; // avoid dividing by 0 in the bar

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Hello, {user?.name} 👋</h1>
          <p className="muted">Here is what is happening in your projects.</p>
        </div>
      </div>

      <section className="stats-grid">
        <StatCard label="Total projects" value={stats.total_projects} />
        <StatCard label="Active projects" value={stats.active_projects} tone="blue" />
        <StatCard label="Total tasks" value={stats.total_tasks} />
        <StatCard label="Completed tasks" value={stats.completed_tasks} tone="green" />
        <StatCard label="Pending tasks" value={stats.pending_tasks} tone="amber" />
        <StatCard label="Overdue tasks" value={stats.overdue_tasks} tone={stats.overdue_tasks ? "red" : ""} />
        <StatCard label="My open tasks" value={stats.my_open_tasks} />
        <StatCard label="Completion rate" value={`${stats.completion_rate}%`} tone="green" />
      </section>

      <section className="card">
        <h2>Tasks by status</h2>
        <div className="progress" aria-label="Tasks by status">
          <div className="progress-todo" style={{ width: `${(s.todo / total) * 100}%` }} />
          <div className="progress-progress" style={{ width: `${(s.in_progress / total) * 100}%` }} />
          <div className="progress-done" style={{ width: `${(s.completed / total) * 100}%` }} />
        </div>
        <div className="legend">
          <span><i className="dot dot-todo" /> Todo: {s.todo}</span>
          <span><i className="dot dot-progress" /> In Progress: {s.in_progress}</span>
          <span><i className="dot dot-done" /> Completed: {s.completed}</span>
        </div>
      </section>

      <section className="card">
        <div className="section-header">
          <h2>My tasks in progress</h2>
          <Link to="/tasks?assigned_to_me=true">View all my tasks →</Link>
        </div>
        {myTasks.length === 0 ? (
          <EmptyState title="Nothing in progress" text="Tasks assigned to you and in progress show up here." />
        ) : (
          <TaskTable tasks={myTasks} />
        )}
      </section>
    </>
  );
}
