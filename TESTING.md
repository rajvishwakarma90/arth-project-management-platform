# Testing Document

This project is tested at three levels:

| Level | What it checks | Tool | Where |
|-------|----------------|------|-------|
| **Unit tests** | One function alone (e.g. a PBAC policy), with no server or database | pytest | `backend/tests/test_policies.py`, `test_policy_config.py` |
| **API tests** | Real HTTP requests to endpoints against a fresh in-memory database | pytest + FastAPI TestClient | `backend/tests/test_*.py` |
| **Manual / Postman tests** | The running server, request by request | Postman / Postman CLI | `postman/` |

## How to run

```bash
cd backend
python -m pytest            # all tests
python -m pytest -v         # one line per test
python -m pytest tests/test_projects.py   # one file
```

Postman (with the server running on port 8000):
```bash
postman collection run postman/ARTH-PM.postman_collection.json -e postman/ARTH-PM.local.postman_environment.json
```

Each API test gets a **new empty in-memory SQLite database**, so tests never depend on each other and never touch real data.

---

## Test cases

Status legend: ✅ Pass · ❌ Fail

### A. Authentication (API tests: `test_auth.py`)

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| A-01 | Register with valid data | POST /api/auth/register | 201, email lowercased, no password in response | ✅ |
| A-02 | Register with an existing email | Register the same email twice | 409 Conflict | ✅ |
| A-03 | Register with a weak password | password = "onlyletters" | 422, error on field `password` | ✅ |
| A-04 | Register with an invalid email | email = "not-an-email" | 422 | ✅ |
| A-05 | Login with correct credentials | POST /api/auth/login | 200, access_token returned | ✅ |
| A-06 | Login with a wrong password | wrong password | 401 "Invalid email or password" | ✅ |
| A-07 | Access /me without a token | GET /api/auth/me, no header | 401 | ✅ |
| A-08 | Access /me with a garbage token | Bearer garbage.token.value | 401 | ✅ |
| A-09 | Access /me with a valid token | login → GET /me | 200, correct user id | ✅ |
| A-10 | Use a token after logout | logout → GET /me with the same token | 401 | ✅ |

### B. PBAC policies (unit tests: `test_policies.py`)

Users: **owner** (created the project), **member**, **assignee** (member the task is assigned to), **outsider** (not a member).

| ID | Policy | Scenario | Expected | Status |
|----|--------|----------|----------|--------|
| B-01 | Project view | owner / member views | Allowed | ✅ |
| B-02 | Project view | outsider views | Denied | ✅ |
| B-03 | Project update | owner / member updates | Owner allowed, member denied | ✅ |
| B-04 | Project delete | owner / member / outsider deletes | Only owner allowed | ✅ |
| B-05 | Manage members | owner / member | Only owner allowed | ✅ |
| B-06 | Task create | member / outsider creates | Member allowed, outsider denied | ✅ |
| B-07 | Task update | creator / assignee updates | Allowed | ✅ |
| B-08 | Task update | project owner (not creator/assignee) / outsider | Denied | ✅ |
| B-09 | Task delete | owner deletes a Todo task | Allowed | ✅ |
| B-10 | Task delete | owner deletes an In Progress task | Denied | ✅ |
| B-11 | Task delete | non-owner deletes | Denied | ✅ |
| B-12 | Task complete | assignee completes a task with full info | Allowed | ✅ |
| B-13 | Task complete | task has no assignee | 422 BusinessRuleError | ✅ |
| B-14 | Task complete | task description is blank | 422 BusinessRuleError | ✅ |
| B-15 | Task complete | outsider tries | 403 (permission checked before business rules) | ✅ |
| B-16 | Engine | allowed action | authorize() returns quietly | ✅ |
| B-17 | Engine | denied action | authorize() raises 403 | ✅ |

### B2. Configurable policy file (unit tests: `test_policy_config.py`)

The rules live in `backend/app/authorization/policies.json`. These tests prove the file is checked at startup and that editing it changes behaviour.

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| B2-01 | Built-in file is valid | load `policies.json` | Loads; every action has rules | ✅ |
| B2-02 | File does not exist | load a missing path | PolicyConfigError "not found" | ✅ |
| B2-03 | File is not JSON | load `{ this is not json` | PolicyConfigError "not valid JSON" | ✅ |
| B2-04 | Typo in a condition | `"is_projet_owner"` | PolicyConfigError "unknown condition" | ✅ |
| B2-05 | Unknown action | add `"project:archive"` | PolicyConfigError "Unknown action" | ✅ |
| B2-06 | Action forgotten | remove `"task:delete"` | PolicyConfigError "No rules defined for: task:delete" | ✅ |
| B2-07 | Rule without message | remove `"deny"` | PolicyConfigError "'deny' message is required" | ✅ |
| B2-08 | Task condition on a project action | `project:update` uses `is_task_creator` | PolicyConfigError "needs a task" | ✅ |
| B2-09 | Unknown required field | `required_fields: ["title","colour"]` | PolicyConfigError "unknown task field" | ✅ |
| B2-10 | Bad error type | `"error": "teapot"` | PolicyConfigError | ✅ |
| B2-11 | Default rules | owner deletes an In Progress task | Denied: "Only tasks with status 'Todo' can be deleted" | ✅ |
| B2-12 | Rule removed from JSON | drop the `task_is_todo` rule, same delete | Allowed (no code change) | ✅ |
| B2-13 | Required field added in JSON | add `"due_date"` to `required_fields` | 422 "Missing required information: due_date" | ✅ |

### C. Projects (API tests: `test_projects.py`)

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| C-01 | Create a project | POST /api/projects `{"name":"  Mobile App  "}` | 201, name trimmed, is_owner=true, member_count=1 | ✅ |
| C-02 | Create without login | no token | 401 | ✅ |
| C-03 | Create with a 1-char name | `{"name":"A"}` | 422 | ✅ |
| C-04 | List shows only my projects | other user lists | total = 0 | ✅ |
| C-05 | List includes projects I'm a member of | add as member → list | total = 1, is_owner=false | ✅ |
| C-06 | Search + pagination | 3 projects, `?search=WEB&limit=1` | total=2, total_pages=2, 1 item | ✅ |
| C-07 | Invalid page | `?page=0` | 422 | ✅ |
| C-08 | Owner views project | GET /api/projects/{id} | 200 | ✅ |
| C-09 | Member views project | member → GET | 200 | ✅ |
| C-10 | Non-member views project | outsider → GET | 403 | ✅ |
| C-11 | View a missing project | GET /api/projects/9999 | 404 | ✅ |
| C-12 | Owner updates project | PUT `{"name":"Website v2"}` | 200, description unchanged | ✅ |
| C-13 | Member updates project | member → PUT | 403 | ✅ |
| C-14 | Update with an empty body | PUT `{}` | 422 | ✅ |
| C-15 | Member deletes project | member → DELETE | 403 | ✅ |
| C-16 | Owner deletes project | DELETE → GET again | 200, then 404; its tasks are deleted too | ✅ |

### D. Project members (API tests: `test_members.py`)

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| D-01 | Owner adds a member by email | POST /members `{"email":"TEAMMATE@test.com"}` | 201; the new member can now view the project | ✅ |
| D-02 | Add the same member twice | POST the same email again | 409 | ✅ |
| D-03 | Add an unregistered email | `{"email":"nobody@test.com"}` | 404 | ✅ |
| D-04 | Member tries to add someone | member → POST /members | 403 | ✅ |
| D-05 | Add member to a missing project | POST /api/projects/9999/members | 404 | ✅ |
| D-06 | Member lists members | member → GET /members | 200, 2 members, owner first | ✅ |
| D-07 | Outsider lists members | outsider → GET /members | 403 | ✅ |
| D-08 | Owner removes a member | DELETE /members/{id} | 200; removed user then gets 403 on the project | ✅ |
| D-09 | Remove the owner | DELETE /members/{owner_id} | 422 | ✅ |
| D-10 | Remove a non-member | DELETE /members/{outsider_id} | 404 | ✅ |
| D-11 | Member tries to remove someone | member → DELETE | 403 | ✅ |
| D-12 | Removed member's tasks | member has an assigned task → removed | task stays, assignee_id = null | ✅ |

### F. Tasks (API tests: `test_tasks.py`)

Users: **owner**, **member** (creates tasks), **assignee**, **outsider**.

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| F-01 | Member creates a task with only a title | 201, status Todo, priority Medium, no assignee | ✅ |
| F-02 | Outsider creates a task | 403 | ✅ |
| F-03 | Assignee is not a project member | 422 "Assignee must be a member of this project" | ✅ |
| F-04 | Due date in the past | 422 | ✅ |
| F-05 | Missing title / invalid priority "Urgent" | 422 | ✅ |
| F-06 | Create in a missing project | 404 | ✅ |
| F-07 | Create task → emails | assignee + owner notified, creator not | ✅ |
| F-08 | Assignee views task | 200, permissions = update ✔ delete ✘ complete ✔ | ✅ |
| F-09 | Outsider views task | 403 | ✅ |
| F-10 | View a missing task | 404 | ✅ |
| F-11 | Creator updates title | 200, other fields unchanged | ✅ |
| F-12 | Assignee updates priority | 200 | ✅ |
| F-13 | Project owner (not creator/assignee) updates | 403 | ✅ |
| F-14 | `"assignee_id": null` | 200, task unassigned | ✅ |
| F-15 | `"title": null` | 422 | ✅ |
| F-16 | Reassign the task | new assignee gets a `task_assigned` email | ✅ |
| F-17 | Assignee → In Progress | 200; creator + owner get a `task_status_changed` email with "Todo -> In Progress" | ✅ |
| F-18 | Complete a task with an assignee + title + description | 200; `task_completed` email | ✅ |
| F-19 | Complete a task without an assignee | 422 | ✅ |
| F-20 | Complete a task without a description | 422 | ✅ |
| F-21 | Add a description and complete in the same PUT | 200 (rule checked on the new data) | ✅ |
| F-22 | Outsider changes status | 403 | ✅ |
| F-23 | Invalid status "Done" | 422 | ✅ |
| F-24 | Owner deletes a Todo task | 200, then 404; creator + assignee get a `task_deleted` email | ✅ |
| F-25 | Owner deletes an In Progress task | 403 "Only tasks with status 'Todo' can be deleted" | ✅ |
| F-26 | Creator (not owner) deletes | 403 | ✅ |
| F-27 | Search "HOMEPAGE" | 2 results (case-insensitive) | ✅ |
| F-28 | Filter priority=High & status=Todo | 2 results, all High | ✅ |
| F-29 | assigned_to_me=true | only my tasks | ✅ |
| F-30 | page=2&limit=3 (4 tasks) | total 4, total_pages 2, 1 item | ✅ |
| F-31 | sort_by=title&order=asc | titles sorted A→Z | ✅ |
| F-32 | Outsider lists tasks | total 0 (never sees other projects) | ✅ |
| F-33 | GET /projects/{id}/tasks as member / outsider | 200 (4 tasks) / 403 | ✅ |
| F-34 | status=Done, sort_by=password, limit=1000 | 422 each | ✅ |
| F-35 | sort_by=priority&order=desc | High, High, Medium, Low (by meaning, not alphabetical) | ✅ |

### G. Dashboard (API tests: `test_dashboard.py`)

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| G-01 | Without a token | 401 | ✅ |
| G-02 | New user | all counts 0, completion_rate 0.0 | ✅ |
| G-03 | 3 projects (one with a pending task), 3 tasks, plus another user's project | total_projects 3, active 1, tasks 3, completed 2, pending 1, overdue 1, rate 66.7; the other user's project isn't counted | ✅ |

### E. Email notifications (unit + API tests: `test_notifications.py`)

The SMTP sender is replaced by a fake recorder (pytest `monkeypatch`), so tests never send real emails.

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| E-01 | `task_assigned` event | Only the assignee is notified | ✅ |
| E-02 | Assignee changes status | Creator + owner notified, not the assignee (the actor) | ✅ |
| E-03 | Owner is also the creator | Owner gets only one email | ✅ |
| E-04 | Task has no assignee | No crash; owner notified | ✅ |
| E-05 | Email content | Subject has the task title; body has the actor, details and "Todo -> In Progress" | ✅ |
| E-06 | Delivery succeeds | Email handed to SMTP; status `sent`, `sent_at` set | ✅ |
| E-07 | SMTP server down | No exception; status `failed`, error saved | ✅ |
| E-08 | Emails disabled | Status `skipped` | ✅ |
| E-09 | GET /api/notifications | Users only see their own notifications | ✅ |
| E-10 | GET /api/notifications without a token | 401 | ✅ |

> End-to-end email delivery (real SMTP → Mailpit inbox) is checked in the Docker setup at `http://localhost:8025`.

### H. Demo data (`test_seed.py`)

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| H-01 | Run the seed twice | 3 users, 2 projects, 8 tasks; the second run adds nothing | ✅ |
| H-02 | Log in as alice@demo.com | 200; dashboard shows 1 project, 5 tasks, 1 overdue | ✅ |

### I. End-to-end UI (`frontend/e2e/smoke-test.mjs`)

Drives a real headless Chrome through the running app (backend :8000 + frontend :5173) and fails on any JavaScript error.
Run: `cd frontend && npm run test:e2e`

| ID | Scenario | Status |
|----|----------|--------|
| I-01 | Visiting /projects while logged out redirects to /login | ✅ |
| I-02 | Register form shows field validation errors | ✅ |
| I-03 | Register through the form → dashboard greeting + stat cards | ✅ |
| I-04 | Create a project in the modal → project page | ✅ |
| I-05 | Owner adds a member by email → "Members (2)" | ✅ |
| I-06 | Adding an unregistered email shows the API message | ✅ |
| I-07 | Create a task assigned to the teammate | ✅ |
| I-08 | **Kanban drag & drop**: drag the card from Todo to In Progress → saved, toast shown | ✅ |
| I-09 | **Kanban**: drop on Completed without a description → 422 message, card jumps back to In Progress | ✅ |
| I-10 | Task details: completing without a description shows the 422 rule message | ✅ |
| I-11 | Delete button hidden for an In Progress task (PBAC permissions) | ✅ |
| I-12 | Edit the task to add a description, then complete it | ✅ |
| I-13 | Tasks page: search + status filter; empty state when nothing matches | ✅ |
| I-14 | Dashboard shows 100% completion | ✅ |
| I-15 | Notifications page loads | ✅ |
| I-16 | Unknown URL shows the "Page not found" page | ✅ |
| I-17 | Logout (with confirm dialog) → /login, and protected pages redirect again | ✅ |
| I-18 | Login through the form → dashboard | ✅ |

Result: **18 passed, 0 failed, 0 JavaScript errors**

### J. Continuous integration

`.github/workflows/ci.yml` runs on every push: all pytest tests → frontend production build → `docker compose up --build` with PostgreSQL, then checks `/health`, the frontend page, a registration through Nginx, and the seed script.

---

## Latest run

pytest:
```
118 passed in ~6s
```

Postman CLI (against the running server):
```
requests 48 executed, 0 failed · assertions 63 executed, 0 failed
```
