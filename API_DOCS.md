# API Documentation

Base URL (local): `http://localhost:8000`
Interactive docs: `http://localhost:8000/docs` (Swagger UI) · `http://localhost:8000/redoc`
Postman: import `postman/ARTH-PM.postman_collection.json` + `postman/ARTH-PM.local.postman_environment.json`

---

## 1. Conventions

### Authentication
All endpoints except `register`, `login` and `health` need a JWT in the header:

```
Authorization: Bearer <access_token>
```

### Response format
Every response uses the same envelope.

**Success**
```json
{ "success": true, "message": "Project created", "data": { ... } }
```

**Error**
```json
{ "success": false, "message": "Only the project owner can delete this project", "errors": null }
```

**Validation error (422)**: `errors` lists each invalid field:
```json
{
  "success": false,
  "message": "Validation failed",
  "errors": [{ "field": "name", "message": "String should have at least 2 characters" }]
}
```

### Paginated lists
List endpoints accept `?page=1&limit=10` (limit max 100) and return:
```json
{ "items": [ ... ], "total": 42, "page": 1, "limit": 10, "total_pages": 5 }
```

### Status codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 201 | Created |
| 401 | Not logged in: token missing, invalid, expired or logged out |
| 403 | Logged in, but a PBAC policy denies the action |
| 404 | Resource not found |
| 409 | Conflict (e.g. email already registered) |
| 422 | Invalid input, or a business rule is broken (e.g. completing a task with no assignee) |
| 500 | Unexpected server error (details are logged, never returned) |

---

## 2. Authentication

### POST `/api/auth/register`
Create an account. **Auth:** none.

Request
```json
{ "name": "Rahul Sharma", "email": "rahul@example.com", "password": "StrongPass1" }
```
Rules: name 2–100 chars · valid email (stored lowercase) · password 8–72 chars with at least one letter and one number.

Response `201`
```json
{
  "success": true,
  "message": "Registration successful",
  "data": { "id": 1, "name": "Rahul Sharma", "email": "rahul@example.com", "created_at": "2026-12-01T10:00:00Z" }
}
```
Errors: `409` email already exists · `422` invalid fields.

### POST `/api/auth/login`
**Auth:** none.

Request
```json
{ "email": "rahul@example.com", "password": "StrongPass1" }
```
Response `200`
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": { "id": 1, "name": "Rahul Sharma", "email": "rahul@example.com", "created_at": "..." }
  }
}
```
Errors: `401` "Invalid email or password" (the same message for an unknown email and a wrong password).

### POST `/api/auth/logout`
Revokes the current token, so it can't be used again. **Auth:** required.
Response `200` `{ "success": true, "message": "Logged out successfully", "data": null }`

### GET `/api/auth/me`
Returns the logged-in user. **Auth:** required.
Errors: `401`.

---

## 3. Projects

| Method | URL | Who is allowed (PBAC) |
|--------|-----|------------------------|
| POST | `/api/projects` | any logged-in user (becomes the owner) |
| GET | `/api/projects` | any logged-in user (sees only their projects) |
| GET | `/api/projects/{id}` | project **members** |
| PUT | `/api/projects/{id}` | project **owner** |
| DELETE | `/api/projects/{id}` | project **owner** |

**Project object**
```json
{
  "id": 1,
  "name": "Website Redesign",
  "description": "New landing page",
  "owner": { "id": 1, "name": "Rahul Sharma", "email": "rahul@example.com" },
  "member_count": 3,
  "task_count": 12,
  "is_owner": true,
  "created_at": "2026-12-01T10:00:00Z",
  "updated_at": "2026-12-01T10:00:00Z"
}
```

### POST `/api/projects`
Request
```json
{ "name": "Website Redesign", "description": "New landing page" }
```
Rules: name 2–150 chars (trimmed) · description optional, max 2000 chars.
The creator becomes the **owner** and is added as the first **member**.
Response `201` → Project object. Errors: `401`, `422`.

### GET `/api/projects`
Lists the projects the user is a member of (including ones they own), newest first.

| Query param | Default | Description |
|-------------|---------|-------------|
| `search` | — | case-insensitive match on the project name |
| `page` | 1 | page number (≥ 1) |
| `limit` | 10 | items per page (1–100) |

Example: `GET /api/projects?search=web&page=1&limit=10`
Response `200` → paginated list of Project objects. Errors: `401`, `422` (invalid page/limit).

### GET `/api/projects/{id}`
Response `200` → Project object.
Errors: `401` · `403` "Only project members can view this project" · `404` "Project not found".

### PUT `/api/projects/{id}`
Send only the fields you want to change (at least one).
```json
{ "name": "Website Redesign v2" }
```
Response `200` → updated Project object.
Errors: `401` · `403` "Only the project owner can update this project" · `404` · `422`.

### DELETE `/api/projects/{id}`
Deletes the project **and all its members and tasks** (cascade).
Response `200` `{ "success": true, "message": "Project deleted", "data": null }`
Errors: `401` · `403` "Only the project owner can delete this project" · `404`.

---

## 4. Project Members

| Method | URL | Who is allowed (PBAC) |
|--------|-----|------------------------|
| GET | `/api/projects/{id}/members` | project **members** |
| POST | `/api/projects/{id}/members` | project **owner** |
| DELETE | `/api/projects/{id}/members/{user_id}` | project **owner** |

**Member object**
```json
{ "user_id": 2, "name": "Priya", "email": "priya@example.com", "is_owner": false, "joined_at": "2026-12-01T10:05:00Z" }
```

### GET `/api/projects/{id}/members`
Returns all members, oldest first (so the owner is listed first). Not paginated, because a project has a small team.
Response `200` → list of Member objects.
Errors: `401` · `403` "Only project members can view this project" · `404` project not found.

### POST `/api/projects/{id}/members`
Adds an **already registered** user by email.
```json
{ "email": "priya@example.com" }
```
Response `201` → Member object.
Errors: `401` · `403` "Only the project owner can add or remove members" · `404` project not found / "No registered user found with this email" · `409` "This user is already a member of the project" · `422` invalid email.

### DELETE `/api/projects/{id}/members/{user_id}`
Removes a member. Tasks assigned to that user **in this project** become unassigned (they are not deleted).
Response `200` `{ "success": true, "message": "Member removed", "data": null }`
Errors: `401` · `403` not the owner · `404` project not found / "This user is not a member of the project" · `422` "The project owner cannot be removed from the project".

---

## 5. Notifications (task emails)

Every task event sends an email to the people involved and saves a record in the `notifications` table.

| Event | Who gets the email |
|-------|--------------------|
| `task_created` | assignee + project owner |
| `task_assigned` | the new assignee |
| `task_updated` | creator + assignee + project owner |
| `task_status_changed` | creator + assignee + project owner |
| `task_completed` | creator + assignee + project owner |
| `task_deleted` | creator + assignee |

The person who performed the action is never emailed about it, and nobody gets the same email twice.

**How sending works:** the API saves `pending` notifications and responds right away. A FastAPI background task then sends the emails over SMTP and marks each one `sent`, `failed` (the error is stored) or `skipped` (when `EMAIL_ENABLED=false`). A mail-server problem never breaks the API.

Example email:
```
Subject: [ARTH PM] Task status changed: Build login page

Hi Owner,

Priya changed the status of a task in project "Website".

Task:      Build login page
Status:    In Progress
Priority:  High
Assignee:  Priya
Due date:  2026-12-10

What changed:
  - status: Todo -> In Progress

- ARTH Project Management Platform
```

### GET `/api/notifications`
The logged-in user's notifications, newest first. **Auth:** required. Query: `page`, `limit`.
Users only ever see their own notifications.

Response `200`
```json
{
  "success": true,
  "message": "Notifications fetched",
  "data": {
    "items": [
      {
        "id": 12,
        "task_id": 5,
        "event_type": "task_assigned",
        "subject": "[ARTH PM] Task assigned to you: Build login page",
        "body": "Hi Priya, ...",
        "status": "sent",
        "created_at": "2026-12-01T11:00:00Z",
        "sent_at": "2026-12-01T11:00:01Z"
      }
    ],
    "total": 1, "page": 1, "limit": 10, "total_pages": 1
  }
}
```
Errors: `401`.

---

## 6. Health

### GET `/health`
**Auth:** none. Response `{ "status": "ok", "environment": "development" }`
