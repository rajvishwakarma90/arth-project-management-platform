/*
 * A list of tasks. On wide screens it looks like a table; on phones each
 * row becomes a card (see .task-table in styles.css).
 */
import { Link } from "react-router-dom";
import { formatDate } from "../utils/helpers";
import { PriorityBadge, StatusBadge } from "./ui";

export default function TaskTable({ tasks, showProject = true }) {
  return (
    <div className={`task-table ${showProject ? "" : "no-project"}`} role="table" aria-label="Tasks">
      <div className="task-row task-head" role="row">
        <span role="columnheader">Task</span>
        {showProject && <span role="columnheader">Project</span>}
        <span role="columnheader">Status</span>
        <span role="columnheader">Priority</span>
        <span role="columnheader">Assignee</span>
        <span role="columnheader">Due</span>
      </div>
      {tasks.map((task) => (
        <div className="task-row" role="row" key={task.id}>
          <span role="cell" className="task-title">
            <Link to={`/tasks/${task.id}`}>{task.title}</Link>
          </span>
          {showProject && (
            <span role="cell" className="muted">
              <Link to={`/projects/${task.project_id}`}>{task.project_name}</Link>
            </span>
          )}
          <span role="cell">
            <StatusBadge status={task.status} />
          </span>
          <span role="cell">
            <PriorityBadge priority={task.priority} />
          </span>
          <span role="cell">{task.assignee?.name || <span className="muted">Unassigned</span>}</span>
          <span role="cell" className={task.is_overdue ? "overdue" : ""}>
            {formatDate(task.due_date)}
            {task.is_overdue && " (overdue)"}
          </span>
        </div>
      ))}
    </div>
  );
}
