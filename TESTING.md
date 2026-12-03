# Testing Document

This project is tested at three levels:

| Level | What it checks | Tool | Where |
|-------|----------------|------|-------|
| **Unit tests** | One function alone (e.g. a PBAC policy), with no server or database | pytest | `backend/tests/test_policies.py`, `test_policy_config.py`, `test_reminders.py` |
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

Status legend: Pass / Fail

### A. Authentication (API tests: `test_auth.py`)

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| A-01 | Register with valid data | POST /api/auth/register | 201, email lowercased, no password in response | Pass |
| A-02 | Register with an existing email | Register the same email twice | 409 Conflict | Pass |
| A-03 | Register with a weak password | password = "onlyletters" | 422, error on field `password` | Pass |
| A-04 | Register with an invalid email | email = "not-an-email" | 422 | Pass |
| A-05 | Login with correct credentials | POST /api/auth/login | 200, access_token returned | Pass |
| A-06 | Login with a wrong password | wrong password | 401 "Invalid email or password" | Pass |
| A-07 | Access /me without a token | GET /api/auth/me, no header | 401 | Pass |
| A-08 | Access /me with a garbage token | Bearer garbage.token.value | 401 | Pass |
| A-09 | Access /me with a valid token | login → GET /me | 200, correct user id | Pass |
| A-10 | Use a token after logout | logout → GET /me with the same token | 401 | Pass |

### B. PBAC policies (unit tests: `test_policies.py`)

Users: **owner** (created the project), **member**, **assignee** (member the task is assigned to), **outsider** (not a member).

| ID | Policy | Scenario | Expected | Status |
|----|--------|----------|----------|--------|
| B-01 | Project view | owner / member views | Allowed | Pass |
| B-02 | Project view | outsider views | Denied | Pass |
| B-03 | Project update | owner / member updates | Owner allowed, member denied | Pass |
| B-04 | Project delete | owner / member / outsider deletes | Only owner allowed | Pass |
| B-05 | Manage members | owner / member | Only owner allowed | Pass |
| B-06 | Task create | member / outsider creates | Member allowed, outsider denied | Pass |
| B-07 | Task update | creator / assignee updates | Allowed | Pass |
| B-08 | Task update | project owner (not creator/assignee) / outsider | Denied | Pass |
| B-09 | Task delete | owner deletes a Todo task | Allowed | Pass |
| B-10 | Task delete | owner deletes an In Progress task | Denied | Pass |
| B-11 | Task delete | non-owner deletes | Denied | Pass |
| B-12 | Task complete | assignee completes a task with full info | Allowed | Pass |
| B-13 | Task complete | task has no assignee | 422 BusinessRuleError | Pass |
| B-14 | Task complete | task description is blank | 422 BusinessRuleError | Pass |
| B-15 | Task complete | outsider tries | 403 (permission checked before business rules) | Pass |
| B-16 | Engine | allowed action | authorize() returns quietly | Pass |
| B-17 | Engine | denied action | authorize() raises 403 | Pass |
| B-18 | Document view | owner / member / outsider | Owner + member allowed, outsider denied | Pass |
| B-19 | Document manage | owner / member / outsider | Only owner allowed | Pass |

### B2. Configurable policy file (unit tests: `test_policy_config.py`)

The rules live in `backend/app/authorization/policies.json`. These tests prove the file is checked at startup and that editing it changes behaviour.

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| B2-01 | Built-in file is valid | load `policies.json` | Loads; every action has rules | Pass |
| B2-02 | File does not exist | load a missing path | PolicyConfigError "not found" | Pass |
| B2-03 | File is not JSON | load `{ this is not json` | PolicyConfigError "not valid JSON" | Pass |
| B2-04 | Typo in a condition | `"is_projet_owner"` | PolicyConfigError "unknown condition" | Pass |
| B2-05 | Unknown action | add `"project:archive"` | PolicyConfigError "Unknown action" | Pass |
| B2-06 | Action forgotten | remove `"task:delete"` | PolicyConfigError "No rules defined for: task:delete" | Pass |
| B2-07 | Rule without message | remove `"deny"` | PolicyConfigError "'deny' message is required" | Pass |
| B2-08 | Task condition on a project action | `project:update` uses `is_task_creator` | PolicyConfigError "needs a task" | Pass |
| B2-09 | Unknown required field | `required_fields: ["title","colour"]` | PolicyConfigError "unknown task field" | Pass |
| B2-10 | Bad error type | `"error": "teapot"` | PolicyConfigError | Pass |
| B2-11 | Default rules | owner deletes an In Progress task | Denied: "Only tasks with status 'Todo' can be deleted" | Pass |
| B2-12 | Rule removed from JSON | drop the `task_is_todo` rule, same delete | Allowed (no code change) | Pass |
| B2-13 | Required field added in JSON | add `"due_date"` to `required_fields` | 422 "Missing required information: due_date" | Pass |

### C. Projects (API tests: `test_projects.py`)

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| C-01 | Create a project | POST /api/projects `{"name":"  Mobile App  "}` | 201, name trimmed, is_owner=true, member_count=1 | Pass |
| C-02 | Create without login | no token | 401 | Pass |
| C-03 | Create with a 1-char name | `{"name":"A"}` | 422 | Pass |
| C-04 | List shows only my projects | other user lists | total = 0 | Pass |
| C-05 | List includes projects I'm a member of | add as member → list | total = 1, is_owner=false | Pass |
| C-06 | Search + pagination | 3 projects, `?search=WEB&limit=1` | total=2, total_pages=2, 1 item | Pass |
| C-07 | Invalid page | `?page=0` | 422 | Pass |
| C-08 | Owner views project | GET /api/projects/{id} | 200 | Pass |
| C-09 | Member views project | member → GET | 200 | Pass |
| C-10 | Non-member views project | outsider → GET | 403 | Pass |
| C-11 | View a missing project | GET /api/projects/9999 | 404 | Pass |
| C-12 | Owner updates project | PUT `{"name":"Website v2"}` | 200, description unchanged | Pass |
| C-13 | Member updates project | member → PUT | 403 | Pass |
| C-14 | Update with an empty body | PUT `{}` | 422 | Pass |
| C-15 | Member deletes project | member → DELETE | 403 | Pass |
| C-16 | Owner deletes project | DELETE → GET again | 200, then 404; its tasks are deleted too | Pass |
| C-17 | Times are sent as UTC | create a project | `created_at` / `updated_at` end with `Z` (browser shows local time) | Pass |

### D. Project members (API tests: `test_members.py`)

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| D-01 | Owner adds a member by email | POST /members `{"email":"TEAMMATE@test.com"}` | 201; the new member can now view the project | Pass |
| D-02 | Add the same member twice | POST the same email again | 409 | Pass |
| D-03 | Add an unregistered email | `{"email":"nobody@test.com"}` | 404 | Pass |
| D-04 | Member tries to add someone | member → POST /members | 403 | Pass |
| D-05 | Add member to a missing project | POST /api/projects/9999/members | 404 | Pass |
| D-06 | Member lists members | member → GET /members | 200, 2 members, owner first | Pass |
| D-07 | Outsider lists members | outsider → GET /members | 403 | Pass |
| D-08 | Owner removes a member | DELETE /members/{id} | 200; removed user then gets 403 on the project | Pass |
| D-09 | Remove the owner | DELETE /members/{owner_id} | 422 | Pass |
| D-10 | Remove a non-member | DELETE /members/{outsider_id} | 404 | Pass |
| D-11 | Member tries to remove someone | member → DELETE | 403 | Pass |
| D-12 | Removed member's tasks | member has an assigned task → removed | task stays, assignee_id = null | Pass |
| D-13 | Added member is notified | owner adds teammate | 1 `member_added` notification to the teammate only, subject "You were added to project: Website", `project_id` set (Open project link), shown in their GET /notifications | Pass |
| D-14 | Failed add sends nothing | add the same member twice (409) | still only 1 `member_added` notification | Pass |

### D2. Project documents - SOP / SOW links (API tests: `test_documents.py`)

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| D2-01 | Owner adds a SOW link | POST /documents `{title, url: https://drive..., doc_type: SOW}` | 201, `added_by` = owner | Pass |
| D2-02 | No type given | POST without `doc_type` | 201, type `Other` | Pass |
| D2-03 | Member adds a link | member → POST | 403 "Only the project owner can add or remove documents" | Pass |
| D2-04 | Outsider adds a link | outsider → POST | 403 | Pass |
| D2-05 | Unsafe / invalid links | `javascript:alert(...)`, `http://...`, no scheme, `https://` (no host), space inside, `ftp://...` | 422 "Link must be a valid https:// URL" (6 cases) | Pass |
| D2-06 | Other validation | 1-letter title / type "PDF" / no url | 422 each | Pass |
| D2-07 | Missing project | POST /api/projects/9999/documents | 404 | Pass |
| D2-08 | Member lists links | member → GET | 200, newest first | Pass |
| D2-09 | Outsider lists links | outsider → GET | 403 "Only project members can view this project's documents" | Pass |
| D2-10 | No token | GET without token | 401 | Pass |
| D2-11 | Owner removes a link | DELETE /documents/{id} | 200, list is empty | Pass |
| D2-12 | Member removes a link | member → DELETE | 403 | Pass |
| D2-13 | Remove a missing link | DELETE /documents/9999 | 404 | Pass |
| D2-14 | Remove through another project's URL | DELETE /projects/{other}/documents/{id} | 404, link still there | Pass |
| D2-15 | Project deleted | DELETE /projects/{id} | its document links are deleted too (CASCADE) | Pass |

### D3. Activity timeline / audit log (API tests: `test_activity.py`)

Story: owner creates "Website" and adds member; member creates task "Login page" assigned to themself; outsider is not in the project.

| ID | Scenario | Steps | Expected | Status |
|----|----------|-------|----------|--------|
| D3-01 | Project created + member added | GET /projects/{id}/activity | `member_added` (target "Member") then `project_created`, newest first, `created_at` ends with `Z` | Pass |
| D3-02 | Task created | member creates an assigned task | `task_created`, target "Login page", details = assignee, `task_id` set | Pass |
| D3-03 | Status changed | PATCH status → In Progress | `task_status_changed`, details "Todo -> In Progress" | Pass |
| D3-04 | Assign / unassign | PUT assignee = owner, then null | `task_assigned` with "Owner", then with `null` | Pass |
| D3-05 | Other edits | PUT priority = Low | no new entry (only the listed events are tracked) | Pass |
| D3-06 | No real change | PATCH status to the same value | no new entry | Pass |
| D3-07 | Task deleted | owner deletes the Todo task | `task_deleted` with the title kept; every entry about it now has `task_id` = null | Pass |
| D3-08 | Member removed | owner removes member | `member_removed`, target "Member" | Pass |
| D3-09 | Forbidden delete | owner deletes an In Progress task (403) | no entry written (same transaction) | Pass |
| D3-10 | Refused completion | complete a task without assignee (422) | no entry written | Pass |
| D3-11 | Member views timeline | member → GET | 200 | Pass |
| D3-12 | Outsider views timeline | outsider → GET | 403 "Only project members can view this project's activity" | Pass |
| D3-13 | Missing project | GET /projects/9999/activity | 404 | Pass |
| D3-14 | No token | GET timeline / feed without token | 401 each | Pass |
| D3-15 | Read-only | POST / DELETE on the timeline URL | 405 each | Pass |
| D3-16 | Outsider's feed | GET /api/activity as outsider | empty | Pass |
| D3-17 | New member's feed | member → GET /api/activity | only their own `member_added` (joined after "project created"); the project tab still shows both | Pass |
| D3-18 | Removed member | removed, then owner creates task "Secret" | feed shows `member_removed` but not "Secret"; timeline now 403 | Pass |
| D3-19 | Project deleted | owner deletes the project | owner's and member's feed start with `project_deleted`, `project_name` "Website", `project_id` null; outsider sees nothing; timeline 404 | Pass |
| D3-20 | Feed only shows my projects | outsider creates "Private" | not in owner's feed, only in outsider's | Pass |
| D3-21 | Pagination | 5 entries, `?page=2&limit=2` | total 5, total_pages 3, 2 items; `limit=101` → 422 | Pass |
| B-20 | Policy `activity:view` (unit, `test_policies.py`) | owner / member / outsider | owner + member allowed, outsider denied | Pass |

### F. Tasks (API tests: `test_tasks.py`)

Users: **owner**, **member** (creates tasks), **assignee**, **outsider**.

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| F-01 | Member creates a task with a title + due date | 201, status Todo, priority Medium, no assignee | Pass |
| F-02 | Outsider creates a task | 403 | Pass |
| F-03 | Assignee is not a project member | 422 "Assignee must be a member of this project" | Pass |
| F-04 | Due date in the past | 422 | Pass |
| F-04a | Create without a due date | 422, field `due_date` | Pass |
| F-04b | Update with `"due_date": null` | 422 (can't be removed) | Pass |
| F-04c | Update the due date to a new date | 200, new date saved | Pass |
| F-05 | Missing title / invalid priority "Urgent" | 422 | Pass |
| F-06 | Create in a missing project | 404 | Pass |
| F-07 | Create task → emails | assignee + owner notified, creator not | Pass |
| F-08 | Assignee views task | 200, permissions = update yes, delete no, complete yes | Pass |
| F-09 | Outsider views task | 403 | Pass |
| F-10 | View a missing task | 404 | Pass |
| F-11 | Creator updates title | 200, other fields unchanged | Pass |
| F-12 | Assignee updates priority | 200 | Pass |
| F-13 | Project owner (not creator/assignee) updates | 403 | Pass |
| F-14 | `"assignee_id": null` | 200, task unassigned | Pass |
| F-15 | `"title": null` | 422 | Pass |
| F-16 | Reassign the task | new assignee gets a `task_assigned` email | Pass |
| F-17 | Assignee → In Progress | 200; creator + owner get a `task_status_changed` email with "Todo -> In Progress" | Pass |
| F-18 | Complete a task with an assignee + title + description | 200; `task_completed` email | Pass |
| F-19 | Complete a task without an assignee | 422 | Pass |
| F-20 | Complete a task without a description | 422 | Pass |
| F-21 | Add a description and complete in the same PUT | 200 (rule checked on the new data) | Pass |
| F-22 | Outsider changes status | 403 | Pass |
| F-23 | Invalid status "Done" | 422 | Pass |
| F-24 | Owner deletes a Todo task | 200, then 404; creator + assignee get a `task_deleted` email | Pass |
| F-25 | Owner deletes an In Progress task | 403 "Only tasks with status 'Todo' can be deleted" | Pass |
| F-26 | Creator (not owner) deletes | 403 | Pass |
| F-27 | Search "HOMEPAGE" | 2 results (case-insensitive) | Pass |
| F-28 | Filter priority=High & status=Todo | 2 results, all High | Pass |
| F-29 | assigned_to_me=true | only my tasks | Pass |
| F-30 | page=2&limit=3 (4 tasks) | total 4, total_pages 2, 1 item | Pass |
| F-31 | sort_by=title&order=asc | titles sorted A→Z | Pass |
| F-32 | Outsider lists tasks | total 0 (never sees other projects) | Pass |
| F-33 | GET /projects/{id}/tasks as member / outsider | 200 (4 tasks) / 403 | Pass |
| F-34 | status=Done, sort_by=password, limit=1000 | 422 each | Pass |
| F-35 | sort_by=priority&order=desc | High, High, Medium, Low (by meaning, not alphabetical) | Pass |

### G. Dashboard (API tests: `test_dashboard.py`)

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| G-01 | Without a token | 401 | Pass |
| G-02 | New user | all counts 0, completion_rate 0.0 | Pass |
| G-03 | 3 projects (one with a pending task), 3 tasks, plus another user's project | total_projects 3, active 1, tasks 3, completed 2, pending 1, overdue 1, rate 66.7; the other user's project isn't counted | Pass |

### E. Email notifications (unit + API tests: `test_notifications.py`)

The SMTP sender is replaced by a fake recorder (pytest `monkeypatch`), so tests never send real emails.

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| E-01 | `task_assigned` event | Only the assignee is notified | Pass |
| E-02 | Assignee changes status | Creator + owner notified, not the assignee (the actor) | Pass |
| E-03 | Owner is also the creator | Owner gets only one email | Pass |
| E-04 | Task has no assignee | No crash; owner notified | Pass |
| E-05 | Email content | Subject has the task title; body has the actor, details and "Todo -> In Progress" | Pass |
| E-06 | Delivery succeeds | Email handed to SMTP; status `sent`, `sent_at` set | Pass |
| E-07 | SMTP server down | No exception; status `failed`, error saved | Pass |
| E-08 | Emails disabled | Status `skipped` | Pass |
| E-09 | GET /api/notifications | Users only see their own notifications | Pass |
| E-10 | GET /api/notifications without a token | 401 | Pass |
| E-11 | New notifications | unread-count = 3 for Alice, 0 for Bob; items have `is_read: false` | Pass |
| E-12 | Mark one as read | 200, `is_read: true`, unread-count 3 → 2 | Pass |
| E-13 | Mark the same one twice | `read_at` keeps the first time | Pass |
| E-14 | Bob marks Alice's notification | 404, Alice's stays unread | Pass |
| E-15 | Mark a missing notification | 404 | Pass |
| E-16 | Alice marks all as read | "3 notification(s) marked as read", Alice 0, Bob's still 1 | Pass |
| E-17 | Unread endpoints without a token | 401 each | Pass |

> End-to-end email delivery (real SMTP → Mailpit inbox) is checked in the Docker setup at `http://localhost:8025`.

### E2. Deadline approaching reminders (`test_reminders.py`)

The job is called directly with a chosen "today" (the background timer is off in tests).

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| E2-01 | Task due tomorrow, assigned | 2 reminders (assignee + creator), subject "Deadline approaching: ...", task and project link set, owner not emailed | Pass |
| E2-02 | Task due today | Reminded | Pass |
| E2-03 | Job runs twice | No duplicate (0 the second time) | Pass |
| E2-04 | Due date moved 5 days later | Not reminded now; reminded again the day before the new date | Pass |
| E2-05 | Task due in 3 days | Not reminded | Pass |
| E2-06 | Task already overdue | Not reminded (not "approaching" any more) | Pass |
| E2-07 | Completed task due tomorrow | Not reminded | Pass |
| E2-08 | No assignee | Only the creator is reminded | Pass |
| E2-09 | Creator is also the assignee | One email | Pass |
| E2-10 | After sending | `due_reminder_sent_for` = the task's due date | Pass |
| E2-11 | GET /api/notifications as assignee | Shows the `task_due_soon` notification | Pass |

### H. Demo data (`test_seed.py`)

| ID | Scenario | Expected | Status |
|----|----------|----------|--------|
| H-01 | Run the seed twice | 3 users, 2 projects, 8 tasks; the second run adds nothing | Pass |
| H-02 | Log in as alice@demo.com | 200; dashboard shows 1 project, 5 tasks, 1 overdue | Pass |
| H-03 | Demo activity history | carol's feed has project created, member added, task created and status changed entries (19 in total) | Pass |

### I. End-to-end UI (`frontend/e2e/smoke-test.mjs`)

Drives a real headless Chrome through the running app (backend :8000 + frontend :5173) and fails on any JavaScript error.
Run: `cd frontend && npm run test:e2e`

| ID | Scenario | Status |
|----|----------|--------|
| I-01 | Visiting /projects while logged out redirects to /login | Pass |
| I-02 | Register form shows field validation errors | Pass |
| I-03 | Register through the form → dashboard greeting + stat cards | Pass |
| I-04 | Create a project in the modal → project page | Pass |
| I-05 | Owner adds a member by email → "Members (2)" | Pass |
| I-06 | Adding an unregistered email shows the API message | Pass |
| I-06a | Clearing the invite email removes that error message immediately | Pass |
| I-06b | Documents: a `javascript:` link shows "Link must be a valid https:// URL"; an https Drive link is added and opens with `rel="noopener noreferrer"` | Pass |
| I-07 | Create a task (with the required due date) assigned to the teammate | Pass |
| I-08 | **Kanban drag & drop**: drag the card from Todo to In Progress → saved, toast shown | Pass |
| I-09 | **Kanban**: drop on Completed without a description → 422 message, card jumps back to In Progress | Pass |
| I-10 | Task details: completing without a description shows the 422 rule message | Pass |
| I-11 | Delete button hidden for an In Progress task (PBAC permissions) | Pass |
| I-12 | Edit the task to add a description, then complete it | Pass |
| I-13 | Tasks page: search + status filter; empty state when nothing matches | Pass |
| I-14 | Dashboard shows 100% completion | Pass |
| I-15 | Notifications page loads | Pass |
| I-15a | The added teammate has a "You were added to project" notification | Pass |
| I-16 | Unknown URL shows the "Page not found" page | Pass |
| I-17 | Logout (with confirm dialog) → /login, and protected pages redirect again | Pass |
| I-18 | Login through the form → dashboard | Pass |
| I-19 | Outsider opens the project link → 403 message; "Try again" shows the message again (no blank page) | Pass |
| I-20 | Teammate sees the red badge with a number; opening an unread item lowers it by one; "Mark all as read" removes the badge and the highlights | Pass |
| I-21 | Teammate (member) sees the document link but no add form and no remove buttons | Pass |
| I-22 | Project **Activity** tab shows "created the project", "added Teammate Smoke", "created task ... and assigned it to ...", "moved ... from Todo to In Progress", with a 12-hour time | Pass |
| I-23 | Owner creates and deletes a project the teammate is in; the teammate opens **Activity** from the sidebar and sees "deleted the project" with "(deleted)" after the name | Pass |

Result: **26 passed, 0 failed, 0 JavaScript errors**

### J. Continuous integration

`.github/workflows/ci.yml` runs on every push: all pytest tests → frontend production build → `docker compose up --build` with PostgreSQL, then checks `/health`, the frontend page, a registration through Nginx, and the seed script.

---

## Latest run

pytest:
```
187 passed in ~20s
```

Postman CLI (against the running server):
```
requests 63 executed, 0 failed · assertions 90 executed, 0 failed
```
