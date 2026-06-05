# Task Management API

A backend-only REST API for managing users, projects, and tasks. Built with
**FastAPI**, **MongoDB** (async via **Motor**), **Pydantic v2**, and **JWT** auth.
Interactive OpenAPI docs are available at `/docs` once running.

---

## Features

- JWT authentication (register / login), bcrypt-hashed passwords
- Projects CRUD with pagination
- Tasks CRUD with combinable filtering (status / assignee / due_date / project_id)
- Referential validation (a task's `project_id` and `assignee` must exist)
- Consistent JSON error shape: `{"detail": "..."}`
- Request-logging middleware, IP-based rate limiting (slowapi)
- Task activity tracking (creation + every status/field change is logged on the task)
- MongoDB indexes created automatically on startup

---

## Tech stack

| Concern        | Choice                          |
|----------------|---------------------------------|
| Language       | Python 3.11+                    |
| Web framework  | FastAPI + Uvicorn               |
| Database       | MongoDB 7 (Motor async driver)  |
| Validation     | Pydantic v2 / pydantic-settings |
| Auth           | python-jose (JWT), passlib[bcrypt] |
| Rate limiting  | slowapi                         |

---

## Project structure

```
app/
  main.py            # app factory, middleware, exception handlers, routers
  config.py          # env settings (pydantic-settings)
  db.py              # Mongo connection lifecycle + index setup
  core/
    security.py      # hashing, JWT create/verify, get_current_user dependency
    logging.py       # request logging middleware
    rate_limit.py    # slowapi limiter
  models/            # Pydantic request/response schemas (+ ObjectId helper)
  crud/              # DB operations per collection
  routes/            # auth.py, projects.py, tasks.py
.env.example
requirements.txt
Dockerfile
docker-compose.yml
TaskAPI.postman_collection.json
```

---

## Environment variables

Copy `.env.example` to `.env` and adjust. Defaults work for local dev.

| Variable                      | Default                       | Description                                  |
|-------------------------------|-------------------------------|----------------------------------------------|
| `APP_NAME`                    | `Task Management API`         | Shown in docs / health check                 |
| `DEBUG`                       | `true`                        | Verbose logging                              |
| `MONGO_URI`                   | `mongodb://localhost:27017`   | Mongo connection string                      |
| `MONGO_DB`                    | `task_management`             | Database name                                |
| `JWT_SECRET`                  | *(change me)*                 | HMAC secret for signing tokens               |
| `JWT_ALGORITHM`               | `HS256`                       | JWT signing algorithm                        |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60`                          | Token lifetime                               |
| `RATE_LIMIT_DEFAULT`          | `100/minute`                  | Global per-IP limit                          |
| `RATE_LIMIT_AUTH`             | `10/minute`                   | Tighter limit on register/login              |

Generate a strong secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Run with Docker (recommended — one command)

Requires Docker Desktop.

```bash
docker compose up --build
```

This starts MongoDB **and** the API together. The API waits for Mongo's
healthcheck before booting.

- API:      http://localhost:8000
- Swagger:  http://localhost:8000/docs
- ReDoc:    http://localhost:8000/redoc

Stop and remove containers:

```bash
docker compose down          # keep data
docker compose down -v       # also wipe the Mongo volume
```

---

## Run locally (without Docker)

You need Python 3.11+ and a running MongoDB on `localhost:27017`.

```bash
# 1. create + activate a virtualenv
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

# 2. install dependencies
pip install -r requirements.txt

# 3. configure env
copy .env.example .env        # Windows
# cp .env.example .env        # macOS/Linux

# 4. run (auto-reload for dev)
uvicorn app.main:app --reload
```

If you don't have a local MongoDB, the quickest option is to run just the
database from compose: `docker compose up mongo`.

---

## API documentation

Base URL: `http://localhost:8000`. All `/projects` and `/tasks` endpoints
require an `Authorization: Bearer <token>` header.

### Auth

| Method | Path             | Auth | Body                          | Success |
|--------|------------------|------|-------------------------------|---------|
| POST   | `/auth/register` | No   | `{name, email, password}`     | 201 → user (no password) |
| POST   | `/auth/login`    | No   | `{email, password}`           | 200 → `{access_token, token_type}` |

### Projects (JWT required)

| Method | Path             | Body / Query                          | Success |
|--------|------------------|---------------------------------------|---------|
| POST   | `/projects`      | `{name, description?, members?[]}`    | 201 → project |
| GET    | `/projects`      | `?skip=&limit=`                       | 200 → `[project]` |
| GET    | `/projects/{id}` | —                                     | 200 / 404 |
| DELETE | `/projects/{id}` | —                                     | 204 / 404 |

`owner` and `created_at` are set by the server. Each id in `members` must be an
existing user.

### Tasks (JWT required)

| Method | Path          | Body / Query                                                   | Success |
|--------|---------------|----------------------------------------------------------------|---------|
| POST   | `/tasks`      | `{title, description?, status, due_date?, project_id, assignee?}` | 201 → task |
| GET    | `/tasks/{id}` | —                                                              | 200 / 404 |
| PUT    | `/tasks/{id}` | any subset of task fields                                      | 200 / 404 |
| DELETE | `/tasks/{id}` | —                                                              | 204 / 404 |
| GET    | `/tasks`      | `?status=&assignee=&due_date=&project_id=&skip=&limit=` (all optional, combinable) | 200 → `[task]` |

- `status` must be one of `todo`, `in_progress`, `done` (anything else → 422).
- `project_id` must reference an existing project; `assignee` an existing user.
- `created_by` and `created_at` are set by the server.

### Error codes

| Code | Meaning                                              |
|------|------------------------------------------------------|
| 400  | Malformed input (e.g. invalid ObjectId)              |
| 401  | Missing / invalid / expired token, bad credentials   |
| 404  | Resource (or referenced resource) not found          |
| 422  | Pydantic validation error (bad/missing fields)       |
| 429  | Rate limit exceeded                                  |
| 500  | Unexpected server error                              |

All errors return `{"detail": "..."}` (422 additionally includes an `errors` array).

### Quick smoke test (curl)

```bash
# register
curl -X POST localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice","email":"alice@example.com","password":"secret123"}'

# login -> copy access_token
curl -X POST localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@example.com","password":"secret123"}'

TOKEN=...   # paste token

# create a project
curl -X POST localhost:8000/projects \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Website Revamp","description":"Q3 site"}'
```

### Postman

Import `TaskAPI.postman_collection.json`. Run **Register** then **Login** — the
login request automatically stores the JWT in the `{{token}}` collection
variable, and create requests store the new `project_id` / `task_id`, so the
remaining requests work without manual copy/paste.

---

## MongoDB design

### Collections

**`users`**
```jsonc
{ "_id": ObjectId, "name": str, "email": str (lowercased, unique),
  "password": str (bcrypt hash), "created_at": datetime }
```

**`projects`**
```jsonc
{ "_id": ObjectId, "name": str, "description": str|null,
  "owner": ObjectId -> users._id,
  "members": [ObjectId -> users._id],
  "created_at": datetime }
```

**`tasks`**
```jsonc
{ "_id": ObjectId, "title": str, "description": str|null,
  "status": "todo"|"in_progress"|"done",
  "due_date": datetime|null,
  "project_id": ObjectId -> projects._id,
  "assignee": ObjectId|null -> users._id,
  "created_by": ObjectId -> users._id,
  "created_at": datetime, "updated_at": datetime|null,
  "activity": [ { "action": str, "detail": str|null,
                  "by": ObjectId, "at": datetime } ] }
```

### Why this shape

- **References, not embedding.** `owner`, `members`, `project_id`, `assignee`,
  and `created_by` are stored as `ObjectId` references. Users and projects are
  shared, long-lived entities referenced from many places; embedding copies of
  them would cause duplication and stale data. References keep a single source
  of truth, and the app validates that referenced ids exist before writing.
- **Activity is embedded.** A task's `activity` log is small, always read
  together with the task, and never queried independently — a textbook case for
  embedding rather than a separate collection. Entries are appended atomically
  with `$push` in the same update that applies the change.
- **Enum status as a plain string** keeps documents queryable/indexable and
  human-readable; Pydantic enforces the allowed set at the edge.

### Indexes (created on startup in `db.py`)

| Collection | Index               | Purpose                                              |
|------------|---------------------|------------------------------------------------------|
| users      | `email` (unique)    | Enforce one account per email; fast login lookup. The unique constraint is the real guard against duplicate registration (not just an app-level check). |
| tasks      | `status`            | Backs `GET /tasks?status=`                            |
| tasks      | `assignee`          | Backs `GET /tasks?assignee=`                          |
| tasks      | `due_date`          | Backs `GET /tasks?due_date=`                          |
| tasks      | `project_id`        | Backs `GET /tasks?project_id=` and per-project views  |
| projects   | `owner`, `members`  | Fast "projects for a user" lookups                    |

Each task filter field is indexed individually so any single-filter query is
served by an index. For frequently combined filters (e.g. `project_id` +
`status`), a compound index could be added later; single-field indexes were
chosen first because the filters are independently optional and combinable.

---

## Extras implemented

- **Request logging** — `RequestLoggingMiddleware` logs `METHOD path -> status (ms)`.
- **Rate limiting** — slowapi, per-IP. Global default plus a tighter limit on
  auth endpoints. Exceeding it returns 429 in the standard error shape.
- **Activity tracking** — every task records a `created` entry, and each update
  appends `status_changed` / `updated` entries with who and when.

## Notes / trade-offs

- `GET /projects` lists all projects (per the spec), not only the caller's.
- `due_date` filtering is an exact datetime match (as specified); a range
  filter (`due_before` / `due_after`) would be a natural extension.
- Validation errors use HTTP 422 (FastAPI's default for schema validation);
  business-rule failures (bad/missing references, malformed ids) use 400/404.
