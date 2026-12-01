/*
 * KANBAN BOARD - the Jira / Trello style view of a project's tasks.
 *
 * Three columns (Todo, In Progress, Completed). Drag a card to another
 * column to change its status. Uses the browser's built-in drag & drop
 * (draggable + onDragStart / onDragOver / onDrop) - no library.
 *
 * PBAC in the UI:
 *   - cards the user can't update (permissions.can_update = false) are
 *     locked and can't be dragged
 *   - the backend still decides: if a move breaks a rule (e.g. completing a
 *     task with no description -> 422), the card jumps back and the
 *     reason is shown in a toast.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { formatDate, STATUSES } from "../utils/helpers";
import Avatar from "./Avatar";
import Icon from "./Icon";
import { PriorityBadge } from "./ui";

const COLUMN_STYLE = { Todo: "todo", "In Progress": "progress", Completed: "done" };

export default function KanbanBoard({ tasks, onMove }) {
  const [draggingId, setDraggingId] = useState(null);
  const [overColumn, setOverColumn] = useState(null);

  function handleDrop(event, status) {
    // The dragged task's id travels inside the drag event itself
    const id = Number(event.dataTransfer.getData("text/plain")) || draggingId;
    const task = tasks.find((t) => t.id === id);
    setDraggingId(null);
    setOverColumn(null);
    if (task && task.status !== status) onMove(task, status);
  }

  return (
    <div className="kanban">
      {STATUSES.map((status) => {
        const columnTasks = tasks.filter((t) => t.status === status);
        return (
          <section
            key={status}
            className={`kanban-column col-${COLUMN_STYLE[status]} ${overColumn === status ? "drag-over" : ""}`}
            onDragOver={(e) => {
              e.preventDefault(); // allow dropping here
              setOverColumn(status);
            }}
            onDragLeave={(e) => {
              if (!e.currentTarget.contains(e.relatedTarget)) setOverColumn(null);
            }}
            onDrop={(e) => {
              e.preventDefault();
              handleDrop(e, status);
            }}
            aria-label={`${status} column`}
          >
            <header className="kanban-column-head">
              <span className="kanban-dot" />
              <h3>{status}</h3>
              <span className="kanban-count">{columnTasks.length}</span>
            </header>

            <div className="kanban-cards">
              {columnTasks.map((task) => {
                const locked = !task.permissions.can_update;
                return (
                  <article
                    key={task.id}
                    className={`kanban-card ${draggingId === task.id ? "dragging" : ""} ${locked ? "locked" : ""}`}
                    draggable={!locked}
                    onDragStart={(e) => {
                      e.dataTransfer.effectAllowed = "move";
                      e.dataTransfer.setData("text/plain", String(task.id));
                      setDraggingId(task.id);
                    }}
                    onDragEnd={() => {
                      setDraggingId(null);
                      setOverColumn(null);
                    }}
                    title={locked ? "Only the creator or assignee can move this task" : "Drag to change status"}
                  >
                    <div className="kanban-card-top">
                      <PriorityBadge priority={task.priority} />
                      {locked ? <Icon name="lock" className="muted" /> : <Icon name="grip" className="grip" />}
                    </div>
                    <Link to={`/tasks/${task.id}`} className="task-title kanban-title">
                      {task.title}
                    </Link>
                    {task.description && <p className="kanban-desc">{task.description}</p>}
                    <footer className="kanban-card-foot">
                      <span className={`kanban-due ${task.is_overdue ? "overdue" : ""}`}>
                        {task.due_date && (
                          <>
                            <Icon name="calendar" />
                            {formatDate(task.due_date)}
                          </>
                        )}
                      </span>
                      {task.assignee ? (
                        <Avatar name={task.assignee.name} size={24} />
                      ) : (
                        <span className="avatar avatar-empty" title="Unassigned" style={{ width: 24, height: 24 }}>
                          ?
                        </span>
                      )}
                    </footer>
                  </article>
                );
              })}
              {columnTasks.length === 0 && <div className="kanban-empty">Drop tasks here</div>}
            </div>
          </section>
        );
      })}
    </div>
  );
}
