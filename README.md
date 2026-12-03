# ARTH Project Management Platform

A lightweight **Jira / Trello-style** project management app. Teams create projects, add members, and manage tasks with statuses, priorities, assignees and due dates.

All access is controlled by a **centralized Policy-Based Access Control (PBAC)** engine, and every task event sends an **email notification**.

| | |
|---|---|
| **Frontend** | React 18 · Vite · React Router · Axios · plain CSS (responsive + dark mode) |
| **Backend** | Python 3.12 · FastAPI · SQLAlchemy 2.0 · Pydantic v2 · Alembic · PyJWT · bcrypt |
| **Database** | PostgreSQL 16 (Docker) · SQLite for quick local development |
| **Email** | Python `smtplib` + FastAPI BackgroundTasks · Mailpit (local inbox) |
| **DevOps** | Docker · Docker Compose · Nginx · GitHub Actions CI |
| **Testing** | pytest (unit + API) · Postman / Postman CLI · headless-Chrome end-to-end test |

**Why this stack**
- **FastAPI**: request validation and Swagger docs come from the type hints, so the API docs never drift from the code; fast and simple to test with `TestClient`.
- **SQLAlchemy 2.0 + Alembic**: typed models, the same code on PostgreSQL and SQLite, and every schema change is a versioned migration file.
- **PostgreSQL**: real foreign keys, CHECK constraints and transactions for relational data (users, projects, members, tasks). SQLite is only for zero-setup local development; CI runs on PostgreSQL.
- **Pydantic v2**: one place for input rules and response shapes, so sensitive fields (like `password_hash`) can never leak.
- **JWT + bcrypt**: stateless login that scales, with a small revocation table for real logout.
- **React 18 + Vite**: a fast dev server and small production build; Context API is enough for this app's shared state (no Redux needed).
- **Plain CSS** instead of a UI library: fewer dependencies and full control over light / dark themes.
- **Docker Compose + Nginx**: one command starts the database, API, frontend and a mail inbox; Nginx serves the React build and forwards `/api` to the backend.

---

## Table of contents

1. [Features](#1-features)
2. [Quick start with Docker (one command)](#2-quick-start-with-docker-one-command)
3. [Local setup without Docker](#3-local-setup-without-docker)
4. [Architecture](#4-architecture)
5. [Policy-Based Access Control (PBAC)](#5-policy-based-access-control-pbac)
6. [Database schema](#6-database-schema)
7. [API overview](#7-api-overview)
8. [Email notifications](#8-email-notifications)
9. [Testing](#9-testing)
10. [Environment variables](#10-environment-variables)
11. [Database migrations](#11-database-migrations)
12. [Assumptions](#12-assumptions)
13. [Design decisions and trade-offs](#13-design-decisions-and-trade-offs)
14. [Project structure](#14-project-structure)

---

## 1. Features

**Authentication**
- Register, login, logout and "who am I" with **JWT** access tokens
- Passwords hashed with **bcrypt**; the hash is never returned by the API
- Real logout: the token's id (`jti`) goes on a revocation list, so it can't be reused

**Projects and members**
- Create / view / update / delete projects; the creator becomes the **owner** and first **member**
- Owner adds members **by email** and can remove them (the owner can't be removed)
- **Activity timeline** (assignment bonus "Activity Timeline" + "Audit Logging"): every project has an **Activity** tab listing who did what and when (project created, member added / removed, task created, assigned, status changed, task deleted). The **Activity** page in the sidebar shows your feed across projects, and keeps entries of deleted projects. Read-only: nobody can edit or delete history
- **Project documents**: the owner attaches links to the project's **SOP**, **SOW** or other files (e.g. Google Drive); every member sees them on the project page. Only `https://` links are accepted
- Project list with **search** and **pagination**

**Tasks**
- Create, view, update, change status, delete
- Title, description, status (`Todo` / `In Progress` / `Completed`), priority (`Low` / `Medium` / `High`), assignee, due date
- **Search** (title + description), **filters** (status, priority, project, assignee, "assigned to me"), **sorting**, **pagination**
- Overdue detection
- Every task tells the frontend what the current user may do (`can_update`, `can_delete`, `can_complete`)

**Kanban board (Jira / Trello style)**
- Each project opens as a board with **Todo / In Progress / Completed** columns, plus **List** and **Activity** tabs
- **Drag & drop** a card to change its status, using the browser's native drag & drop API (no library)
- PBAC in the UI: cards you can't update show a lock icon. If a move breaks a rule (e.g. completing without a description), the server's 422 message is shown and the card jumps back.

**User interface**
- Sidebar app layout, **light / dark theme** toggle (remembered), responsive down to phone width
- Avatars, priority/status badges, project progress bars, a donut chart and priority bars on the dashboard
- Toast messages, confirm dialogs, skeleton loaders, empty and error states
- Task page shows **"Your permissions"**, computed by the server's policies

**Dashboard**
- Total / active / owned projects, total / completed / pending / overdue tasks, my open tasks, completion rate, breakdown by status and priority

**Email notifications**
- Sent on task created, assigned, updated, status changed, completed and deleted
- Sent when someone is **added to a project** ("You were added to project X")
- **Deadline approaching** reminder: a background job emails the assignee + creator of unfinished tasks due today or tomorrow (once per due date)
- Sent in the background after the response; every email is logged as `sent` / `failed` / `skipped`
- In-app notifications page with a **red unread badge** (count, gentle pulse) in the sidebar; opening one marks it read, plus "Mark all as read"

**Quality**
- Centralized error handling with one response format: `{ success, message, data }`
- Request logging, input validation, database constraints
- **187 automated backend tests**, a Postman collection (63 requests), and an end-to-end browser test (26 steps)
- One-command Docker setup and GitHub Actions CI

---

## 2. Quick start with Docker (one command)

**Requirements:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Docker Compose).

```bash
# 1. Get the code
git clone <your-repository-url>
cd arth-project-management-platform

# 2. (Optional) create your own settings - works without this step too
cp .env.example .env            # Windows (cmd):  copy .env.example .env

# 3. Build and start everything
docker compose up --build
```

Wait until the logs show `Application startup complete`, then open:

| URL | What |
|-----|------|
| http://localhost:3000 | **The app** (React) |
| http://localhost:8000/docs | API documentation (Swagger UI) |
| http://localhost:8000/redoc | API documentation (ReDoc) |
| http://localhost:8025 | **Mailpit inbox**: every task email lands here |

**Load demo data** (optional, in a second terminal):
```bash
docker compose exec backend python -m app.seed
```
Demo logins (password for all: `Password123`):

| Email | Role in the demo |
|-------|------------------|
| `alice@demo.com` | owner of "Website Redesign" |
| `bob@demo.com` | owner of "Mobile App", member of "Website Redesign" |
| `carol@demo.com` | member of both projects |

**Useful Docker commands**
```bash
docker compose up --build -d          # start in the background
docker compose ps                     # see running services and health
docker compose logs -f backend        # follow backend logs
docker compose exec backend python -m pytest            # run backend tests in the container
docker compose exec backend python -m alembic current   # current migration
docker compose down                   # stop
docker compose down -v                # stop AND delete the database volume
```

**What starts**
```
             ┌────────────────────────────── docker compose ──────────────────────────────┐
 browser ──► │ frontend (Nginx :3000) ──/api──► backend (FastAPI :8000) ──► db (Postgres) │
             │                                        │                                   │
             │                                        └──SMTP──► mailpit (:1025 / :8025)  │
             └────────────────────────────────────────────────────────────────────────────┘
```
- `db` has a **healthcheck**, so the backend waits until Postgres accepts connections
- The backend runs **`alembic upgrade head`** automatically on start, then starts the API
- The frontend waits until the backend is **healthy**
- Postgres data is kept in the `postgres_data` volume

---

## 3. Local setup without Docker

**Requirements:** Python 3.12+, Node.js 20+.

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux:  source .venv/bin/activate
python -m pip install -r requirements.txt
copy .env.example .env            # macOS/Linux:  cp .env.example .env
python -m alembic upgrade head    # create the tables (SQLite file dev.db)
python -m app.seed                # optional demo data
python -m uvicorn app.main:app --reload
```
The API runs at http://localhost:8000 (Swagger at `/docs`).

> We use `python -m <tool>` (instead of `uvicorn ...` / `alembic ...`) everywhere. It always uses the virtual environment's Python and also works on machines where security policies block `.exe` launchers in `.venv\Scripts`.

By default the local setup uses **SQLite** (`DATABASE_URL=sqlite:///./dev.db`), so no database server is needed. To use PostgreSQL instead, set:
```
DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@localhost:5432/DBNAME
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. The Vite dev server forwards `/api/*` to `http://localhost:8000`.

---

## 4. Architecture

### Request flow (backend)
```
HTTP request
    │
    ▼
┌──────────────┐  CORS + request logging middleware
│   main.py    │  centralized exception handlers (core/exceptions.py)
└──────┬───────┘
       ▼
┌──────────────┐  routers/     - URLs, request/response schemas, status codes
│   Router     │  Depends(get_current_user) - JWT check (core/dependencies.py)
└──────┬───────┘
       ▼
┌──────────────┐  services/    - business logic, transactions
│   Service    │──► authorization/ authorize(user, action, resource)   ◄── PBAC
│              │──► activity_service (timeline entry, same transaction)
└──────┬───────┘──► notification_service (emails after the response)
       ▼
┌──────────────┐  models/      - SQLAlchemy ORM (tables, relationships)
│   Models     │
└──────┬───────┘
       ▼
  PostgreSQL / SQLite
```

**Layers and why**

| Layer | Folder | Responsibility |
|-------|--------|----------------|
| Routers | `app/routers` | HTTP only: parse input, call a service, wrap the output. No business rules. |
| Schemas | `app/schemas` | Pydantic models that validate requests and shape responses (e.g. `password_hash` can never leak) |
| Services | `app/services` | Business logic: "load → authorize → validate → change → notify → commit" |
| Authorization | `app/authorization` | All permission rules in **one** place (PBAC) |
| Models | `app/models` | Database tables and relationships |
| Core | `app/core` | Config, security (JWT/bcrypt), errors, logging, email sender, dependencies |

### Frontend
```
src/
  api/          client.js (Axios + token / 401 interceptors), endpoints.js (all API calls)
  context/      AuthContext (logged-in user), FeedbackContext (toasts + confirm dialogs)
  hooks/        useDebounce (search), useTaskList (filters + pagination), useTheme (light/dark),
                useUnreadCount (red badge in the sidebar)
  components/   Layout (sidebar), KanbanBoard, TaskTable, TaskFilters, forms, Avatar, Icon, UI pieces,
                DocumentsPanel (SOP / SOW links), ActivityFeed (timeline list)
  pages/        Login, Register, Dashboard, Projects, ProjectDetails (Board / List / Activity tabs),
                Tasks, TaskDetails, Notifications, Activity
```
- **Protected routes**: unauthenticated users are redirected to `/login`
- The Axios **request interceptor** adds `Authorization: Bearer <token>`, and the **response interceptor** logs out on `401`
- Buttons (Edit / Delete / status) are shown according to the `permissions` the API computes. The backend still enforces every rule.
- Loading, empty and error states on every page; responsive down to phone width; dark mode

---

## 5. Policy-Based Access Control (PBAC)

### Why PBAC and not RBAC?
**RBAC** asks *"what role do you have?"* (admin / user). **PBAC** asks *"given who you are and the facts about this resource, does a policy allow this action?"*

The same user can edit one task and be refused on another, because the decision depends on **attributes**: who created the task, who it's assigned to, its status, and project membership. There are no roles anywhere in this system.

### How it works
```
service code:   authorize(current_user, Action.TASK_DELETE, task)
                         │
                         ▼
policy_engine.py   POLICIES[Action.TASK_DELETE]  ──►  rules loaded from policies.json
                                                      (every rule must pass, in order)
                                                              │
                                                              ▼
                                                 Decision(allowed, reason, is_business_rule)
                         │
        allowed ─────────┼──► return, code continues
        denied (rule) ───┼──► BusinessRuleError → 422
        denied ──────────┴──► ForbiddenError    → 403
```

| File | Purpose |
|------|---------|
| `authorization/actions.py` | `Action` enum: every action in the system, e.g. `task:delete` |
| `authorization/decision.py` | `Decision` result + helpers `allow()`, `deny()`, `deny_business_rule()` |
| `authorization/policies.json` | **The rules themselves**, as configuration (edit this to change who may do what) |
| `authorization/conditions.py` | Named yes/no checks the rules use: `is_project_owner`, `is_project_member`, `is_task_creator`, `is_task_assignee`, `task_is_todo`, `task_has_assignee` |
| `authorization/policy_loader.py` | Reads `policies.json` and **validates** it at startup |
| `authorization/policy_engine.py` | `authorize()`, `can()`, `check()`: evaluates the loaded rules |

Key properties:
- **Centralized**: no route or service writes `if project.owner_id == user.id` itself
- **Configurable**: rules live in a JSON file (assignment bonus), not in Python code
- **Deny by default**: an action without rules is denied
- **Fail fast**: a typo in the policy file (unknown action, unknown condition, missing message…) stops the app at startup with a clear error, instead of silently allowing or denying people
- **Pure conditions**: easy to unit-test (20 policy tests + 13 policy-file tests, no database)
- **Every denial is logged** with user, action, resource and reason
- **The frontend gets the same answers**: `can()` computes `task.permissions` for the UI

### The policies

| # | Action | Rule | Denied with |
|---|--------|------|-------------|
| 1 | View project (and its members/tasks) | user is a **project member** | 403 |
| 2 | Update project | user is the **project owner** | 403 |
| 3 | Delete project | user is the **project owner** | 403 |
| 4 | Create task | user is a **project member** | 403 |
| 5 | Update task | user is the **task creator OR the assignee** | 403 |
| 6 | Delete task | task status is **Todo AND** user is the **project owner** | 403 |
| 7 | Complete task | user may update it, **and** the task has an **assignee** and **required info** (non-empty title + description) | 403 / **422** |
| + | Manage members | user is the **project owner** | 403 |
| + | View task | user is a **project member** | 403 |
| + | View document links | user is a **project member** | 403 |
| + | Add / remove document links | user is the **project owner** | 403 |
| + | View project activity timeline | user is a **project member** | 403 |

**403 vs 422:** 403 means *"you are not allowed"*. 422 means *"you are allowed, but the task isn't ready"* (e.g. no assignee). Permission is always checked **before** the business rule.

### Changing a rule (configurable policies)
Every action has a list of rules in [`backend/app/authorization/policies.json`](backend/app/authorization/policies.json). **All** rules must pass, in order; the first one that fails gives the error message.

```json
"task:delete": [
  { "any_of": ["is_project_owner"], "deny": "Only the project owner can delete tasks" },
  { "any_of": ["task_is_todo"],     "deny": "Only tasks with status 'Todo' can be deleted" }
],
"task:complete": [
  { "any_of": ["is_task_creator", "is_task_assignee"], "deny": "Only the task creator or the assignee can update this task" },
  { "any_of": ["task_has_assignee"], "deny": "A task must have an assignee before it can be completed", "error": "business_rule" },
  { "required_fields": ["title", "description"], "deny": "Task cannot be completed. Missing required information: {missing}", "error": "business_rule" }
]
```

| Key | Meaning |
|-----|---------|
| `any_of` | Passes if **at least one** of the named conditions is true (OR) |
| `required_fields` | Passes if these task fields are filled; `{missing}` in the message lists the empty ones |
| `deny` | Message returned when the rule fails |
| `error` | `forbidden` → 403 (default) or `business_rule` → 422 |

Examples: remove the `task_is_todo` rule and owners can delete tasks in any status; add `"due_date"` to `required_fields` and completed tasks must have a due date. **No Python change is needed**, just restart the backend. To use a different file, set `POLICY_FILE=/path/to/policies.json`.

---

## 6. Database schema

```
┌──────────────┐        ┌──────────────────┐        ┌──────────────────┐
│    users     │        │  project_members │        │     projects     │
├──────────────┤        ├──────────────────┤        ├──────────────────┤
│ id        PK │◄──┐    │ id            PK │    ┌──►│ id            PK │
│ name         │   ├────│ user_id       FK │    │   │ name             │
│ email  UQ,IX │   │    │ project_id    FK │────┤   │ description      │
│ password_hash│   │    │ joined_at        │    │   │ owner_id  FK ────┼──► users
│ created_at   │   │    │ UQ(project,user) │    │   │ created_at       │
│ updated_at   │   │    └──────────────────┘    │   │ updated_at       │
└──────────────┘   │                            │   └──────────────────┘
       ▲           │    ┌──────────────────┐    │
       │           │    │      tasks       │    │
       │           │    ├──────────────────┤    │
       │           │    │ id            PK │    │
       │           │    │ project_id FK,IX │────┘  ON DELETE CASCADE
       │           ├────│ created_by FK,IX │
       │           └────│ assignee_id FK   │  nullable, ON DELETE SET NULL
       │                │ title            │
       │                │ description      │
       │                │ status   CHECK,IX│  'Todo' | 'In Progress' | 'Completed'
       │                │ priority CHECK,IX│  'Low' | 'Medium' | 'High'
       │                │ due_date         │
       │                │ created_at / updated_at
       │                └──────────────────┘
       │
       │   revoked_tokens: id, jti (UQ), user_id FK, expires_at, revoked_at   (logout)
       ├── notifications:  id, user_id FK, task_id FK (SET NULL), project_id FK (SET NULL),
       │                   event_type, recipient_email, subject, body, status, error,
       │                   created_at, sent_at, read_at (empty = unread)
       ├── project_documents: id, project_id FK (CASCADE), title, url (https only),
                              doc_type CHECK ('SOP' | 'SOW' | 'Other'), added_by FK (SET NULL), created_at
       ├── activity_logs:  id, action, project_id FK (SET NULL), project_name, actor_id FK (SET NULL),
       │                   actor_name, task_id FK (SET NULL), target_name, details, created_at
       └── activity_log_viewers: activity_id FK (CASCADE) + user_id FK (CASCADE) = PK
                           (who may see an entry: the project's members at the moment it happened)

   tasks also has due_reminder_sent_for (the due date a "deadline approaching" email was sent for)
```

Design notes:
- `project_members` is the **many-to-many** join table; a `UNIQUE(project_id, user_id)` constraint blocks duplicates at database level
- Deleting a project **cascades** to its members and tasks; deleting a user **unassigns** their tasks (`SET NULL`)
- Status and priority are stored as text with **CHECK constraints**, which works the same on PostgreSQL and SQLite and is readable in raw SQL
- **Indexes** on every foreign key and on `status`, `priority` and `email`: the columns used for filtering and joins
- Timestamps are timezone-aware and set by the database (`server_default=now()`). They are stored in UTC and the API always sends them with a `Z` (UTC) marker, so the browser shows them in the user's own timezone
- **Activity entries copy the names** (project, task, member) at the moment of the event, so history still reads correctly after a delete; the links to the deleted rows become `NULL`

---

## 7. API overview

Full documentation, with request/response examples and every error code, is in **[API_DOCS.md](API_DOCS.md)**. Interactive docs are at `/docs`.

| Method | Endpoint | Access |
|--------|----------|--------|
| POST | `/api/auth/register` | public |
| POST | `/api/auth/login` | public |
| POST | `/api/auth/logout` | logged in |
| GET | `/api/auth/me` | logged in |
| GET / POST | `/api/projects` | logged in |
| GET / PUT / DELETE | `/api/projects/{id}` | member / owner / owner |
| GET / POST | `/api/projects/{id}/members` | member / owner |
| DELETE | `/api/projects/{id}/members/{user_id}` | owner |
| GET / POST | `/api/projects/{id}/documents` | member / owner |
| DELETE | `/api/projects/{id}/documents/{doc_id}` | owner |
| GET / POST | `/api/projects/{id}/tasks` | member |
| GET | `/api/tasks?search=&status=&priority=&project_id=&assigned_to_me=&sort_by=&order=&page=&limit=` | logged in |
| GET / PUT / DELETE | `/api/tasks/{id}` | member / creator or assignee / owner + Todo |
| PATCH | `/api/tasks/{id}/status` | creator or assignee (+ completion rule) |
| GET | `/api/projects/{id}/activity?page=&limit=` | member (read-only) |
| GET | `/api/activity?page=&limit=` | logged in (own feed only) |
| GET | `/api/dashboard/stats` | logged in |
| GET | `/api/notifications` | logged in |
| GET | `/api/notifications/unread-count` | logged in (own only) |
| PATCH | `/api/notifications/{id}/read` | logged in (own only) |
| PATCH | `/api/notifications/read-all` | logged in (own only) |
| GET | `/health` | public |

**Response format** (every endpoint):
```json
{ "success": true,  "message": "Task created", "data": { } }
{ "success": false, "message": "Only the project owner can delete tasks", "errors": null }
```

**Postman:** import `postman/ARTH-PM.postman_collection.json` and `postman/ARTH-PM.local.postman_environment.json`, then select the "ARTH PM - Local" environment. Login saves the JWT automatically.

---

## 8. Email notifications

| Event | Recipients |
|-------|------------|
| Task created | assignee + project owner |
| Task assigned / reassigned | the new assignee |
| Task updated | creator + assignee + owner |
| Status changed | creator + assignee + owner |
| Task completed | creator + assignee + owner |
| Task deleted | creator + assignee |
| Member added to a project | the person who was added |
| Deadline approaching (task due today/tomorrow, not completed) | assignee + creator, once per due date |

The person who performed the action is **not** emailed, and nobody gets duplicates.

**Two-phase delivery**
1. Inside the request: `notify_task_event()` decides the recipients and saves `pending` rows in `notifications`, all in the same transaction as the task change.
2. After the response: a FastAPI **background task** sends each email over SMTP and marks it `sent`, `failed` (with the error) or `skipped` (when `EMAIL_ENABLED=false`).

So the API never waits for the mail server, and a mail-server outage never breaks a request.

**Deadline reminders** (`app/services/reminder_service.py`): a small background loop starts with the app (FastAPI `lifespan`), checks once at startup and then every `DEADLINE_CHECK_INTERVAL_MINUTES`. It finds tasks that are not Completed and are due within `DEADLINE_REMINDER_DAYS`, creates `task_due_soon` notifications, and stores the reminded due date in `tasks.due_reminder_sent_for` so each due date is reminded only once (moving the due date gives a new reminder). Run one check by hand with `python -m app.services.reminder_service`. No extra scheduler package is needed; with several backend instances you would move this to one scheduled job (cron / Celery beat).

**See the emails:** with Docker, open **http://localhost:8025** (Mailpit). To send real emails, set the SMTP variables (a Gmail example is in `.env.example`).

---

## 9. Testing

Details and the full test-case tables are in **[TESTING.md](TESTING.md)**.

| Type | Tool | Count | Command |
|------|------|-------|---------|
| Unit / job tests (PBAC policies, policy file, notification logic, reminder job, seed) | pytest | 55 | `python -m pytest tests/test_policies.py tests/test_policy_config.py tests/test_reminders.py tests/test_seed.py` |
| API tests (auth, projects, members, tasks, documents, activity, dashboard, notifications) | pytest + TestClient | 132 | `python -m pytest` |
| Postman collection | Postman / Postman CLI | 63 requests, 90 assertions | `postman collection run postman/ARTH-PM.postman_collection.json -e postman/ARTH-PM.local.postman_environment.json` |
| End-to-end UI (incl. Kanban drag & drop) | headless Chrome (no extra packages) | 26 steps | `cd frontend && npm run test:e2e` |

```bash
cd backend
python -m pytest          # 187 passed in ~20 s
```

- Every API test runs against a fresh **in-memory database**, so tests are independent and never touch real data
- Emails are tested with a fake SMTP sender (`monkeypatch`)
- **CI** (GitHub Actions, `.github/workflows/ci.yml`) runs the backend tests, builds the frontend, and starts the whole `docker compose` stack to smoke-test it on every push

---

## 10. Environment variables

Secrets are **never** in the code. They come from environment variables or a `.env` file, which is git-ignored. Templates: [`.env.example`](.env.example) (Docker) and [`backend/.env.example`](backend/.env.example) (local).

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./dev.db` | SQLAlchemy URL (Docker sets the Postgres URL) |
| `SECRET_KEY` | dev value | **Change it.** Signs JWTs. Generate: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `BCRYPT_ROUNDS` | `12` | Password hashing cost |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated frontend URLs |
| `APP_NAME` | `ARTH Project Management Platform` | Title shown in Swagger (`/docs`) |
| `LOG_LEVEL` | `INFO` | Logging level |
| `POLICY_FILE` | empty (built-in `policies.json`) | Path to a custom access-rules file |
| `EMAIL_ENABLED` | `false` (local) / `true` (Docker) | Send emails, or just record them |
| `SMTP_HOST` / `SMTP_PORT` | `localhost` / `1025` | Mail server (`mailpit` in Docker) |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | empty | Mail server login, if needed |
| `SMTP_USE_TLS` | `false` | `true` for Gmail / real servers |
| `SMTP_FROM` | `ARTH PM <no-reply@arth-pm.local>` | Sender address |
| `SMTP_TIMEOUT_SECONDS` | `10` | Give up on a mail server that doesn't answer |
| `DEADLINE_REMINDERS_ENABLED` | `true` | Run the "deadline approaching" reminder job |
| `DEADLINE_REMINDER_DAYS` | `1` | Remind about tasks due within this many days (1 = today or tomorrow) |
| `DEADLINE_CHECK_INTERVAL_MINUTES` | `60` | How often the job checks |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | `arth` / … / `arth_pm` | Docker Postgres credentials |

---

## 11. Database migrations

The schema is managed by **Alembic** (`backend/alembic/versions/`):

| Migration | What it does |
|-----------|--------------|
| `create_users_projects_members_tasks` | users, projects, project_members, tasks + indexes, FKs, CHECK constraints |
| `add_revoked_tokens_table_for_logout` | token revocation list |
| `add_notifications_table_for_task_emails` | email notification log |
| `add_project_id_to_notifications_for_project_links` | `notifications.project_id` (FK, SET NULL) for the "Open project" link; fills it for existing task notifications |
| `add_due_reminder_sent_for_to_tasks` | `tasks.due_reminder_sent_for`: the due date a deadline reminder was already sent for |
| `add_read_at_to_notifications_for_unread_badge` | `notifications.read_at`: when the user opened it (empty = unread) |
| `add_project_documents_table_for_sop_sow_links` | `project_documents` table (SOP / SOW / Other links, CASCADE with the project) |
| `add_activity_logs_and_activity_log_viewers` | `activity_logs` (the timeline / audit history) and `activity_log_viewers` (who may see each entry) |

```bash
cd backend
python -m alembic upgrade head                         # apply all migrations
python -m alembic current                              # show current version
python -m alembic downgrade -1                         # undo the last one
python -m alembic revision --autogenerate -m "message" # create a new one after changing models
```
In Docker, `upgrade head` runs automatically when the backend container starts.

---

## 12. Assumptions

1. **Any registered user can create projects** and automatically becomes the owner and first member.
2. **Only the owner manages members.** Members are added by the email of an **existing** account (no invitations to unregistered emails).
3. **The owner cannot be removed** from their own project, and ownership can't be transferred.
4. **Removing a member unassigns their tasks** in that project (the tasks are kept).
5. **The assignee must be a project member.**
6. **New tasks always start as `Todo`.** The status is changed afterwards.
7. **"Required information" for completion** = a non-empty title **and** description, plus an assignee.
8. **"Active project"** = has at least one task that isn't Completed. **"Pending task"** = Todo or In Progress.
9. **Every task needs a due date, and it can't be in the past.** The assignment marks only the assignee as optional, so the due date is required on create and can be changed but not removed. An existing past due date can be kept when editing. (Tasks created before this rule may have none; they must get one on their next edit.)
10. **The project owner can only update tasks they created or are assigned to.** The assignment says "creator or assignee", so ownership alone doesn't grant edit rights (it does grant delete rights for Todo tasks).
11. Moving a task **out of** Completed is allowed for the creator/assignee.
12. Dashboard numbers cover the projects the user is a **member** of.
13. Emails go to the people involved in the task, never to the person who performed the action.
14. **Project documents are links, not uploaded files.** Teams already keep SOPs and SOWs in Google Drive / Docs, so we store the link (https only). Who can open the file is decided by the file's own sharing settings, not by this app.
15. **The activity timeline tracks the events the assignment lists** (project created, member added, task created, task assigned, task status changed) **plus deletions and member removal** (audit logging). Other edits (title, priority, due date) are not logged, to keep the timeline readable. The project tab shows the full history to current members; the personal feed shows only what happened while you were a member, so a removed member sees their removal but nothing after it, and former members still see "project deleted".

---

## 13. Design decisions and trade-offs

| Decision | Why | Trade-off |
|----------|-----|-----------|
| **Rules in a JSON file + named Python conditions** | Rules can be changed without code; the file is validated at startup; conditions stay small and unit-testable. JSON needs no extra library (YAML would) | Rules are read at startup, so a change needs a restart (a DB policy store would allow live changes, but adds complexity). New *kinds* of conditions still need a small Python function |
| **Stateless JWT + revocation table** | Simple horizontal scaling; real logout | One DB lookup per request; expired rows could be cleaned up by a scheduled job |
| **No refresh tokens** | Keeps the scope small | Users log in again after 60 minutes |
| **Emails via BackgroundTasks** (not Celery/Redis) | No extra infrastructure; the API stays fast | A crash between response and sending can leave a `pending` row (it stays visible in the table and could be retried by a job) |
| **Enums as VARCHAR + CHECK** | Same on PostgreSQL and SQLite; easy migrations | Slightly less strict than a native PG enum type |
| **SQLite for local dev, PostgreSQL in Docker** | Zero-setup local development | Small dialect differences, covered by CI running on Postgres |
| **Offset pagination** | Simple, supports "page X of Y" | Deep pages get slower on huge tables (cursor pagination would fix that) |
| **Plain CSS** instead of a UI library | No extra dependencies; full control | More CSS to write by hand |
| **Document links instead of file uploads** (lighter version of the "File Attachments" bonus) | No file storage, size limits or virus scanning; teams already share SOPs/SOWs in Drive | The app can't control who opens the file (Drive sharing does), and a link can break if the file is moved |
| **Activity viewers stored at write time** (one `activity_log_viewers` row per member) | Former members still see "project deleted"; a removed member never sees later events; the feed is a simple indexed join | More rows (events x members); fine for small teams, a very large project would prefer a different feed design |
| **Activity names copied into each entry** | History survives deletes and renames stay historical | A renamed project shows its old name on old entries |
| **Nginx proxies `/api`** to the backend | One origin for the browser, no CORS issues in production | One more hop |

**Possible next steps:** refresh tokens, task comments, project roles/invitations, rate limiting, retrying failed emails, cursor pagination, more frontend unit tests.

---

## 14. Project structure

```
arth-project-management-platform/
├── docker-compose.yml          # one file to run everything
├── .env.example                # Docker settings template
├── README.md · API_DOCS.md · TESTING.md
├── .github/workflows/ci.yml    # CI: tests + build + docker smoke test
├── postman/                    # Postman collection + environment
├── backend/
│   ├── Dockerfile · requirements.txt · .env.example · alembic.ini · pytest.ini
│   ├── alembic/versions/       # database migrations
│   ├── app/
│   │   ├── main.py             # FastAPI app, middleware, routers
│   │   ├── seed.py             # demo data
│   │   ├── core/               # config, security, exceptions, logging, email, dependencies
│   │   ├── database/           # engine, session, Base
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/            # Pydantic request/response models
│   │   ├── authorization/      # PBAC engine + policies
│   │   ├── services/           # business logic
│   │   └── routers/            # API endpoints
│   └── tests/                  # pytest unit + API tests
└── frontend/
    ├── Dockerfile · nginx.conf · package.json · vite.config.js · .env.example
    ├── e2e/smoke-test.mjs      # end-to-end browser test
    └── src/                    # api, context, hooks, components, pages, styles
```
