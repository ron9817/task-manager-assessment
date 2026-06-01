# Task Manager API

A RESTful task management API built with **Django**, **Django REST Framework**, **PostgreSQL**, and **Docker**.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | Django 5.2 + DRF |
| Auth | SimpleJWT (Bearer tokens) |
| Database | PostgreSQL 16 |
| Containerization | Docker + Docker Compose |
| Server | Gunicorn (2 workers) |
| Docs | drf-spectacular (Swagger UI) |
| Filtering | django-filter |

---

## Project Structure

```
task_manager/
├── config/                  # Django project settings, WSGI, URLs
├── tasks/
│   ├── models.py            # Task model with soft-delete support
│   ├── services.py          # Business logic layer (query scoping, mutations)
│   ├── views.py             # Thin HTTP adapter — delegates to services
│   ├── serializers.py       # Input validation + response shaping
│   ├── permissions.py       # IsOwner object-level permission
│   ├── filters.py           # TaskFilter (status, priority, date range)
│   ├── admin.py             # Admin panel with soft-delete awareness
│   ├── urls.py              # Router registration
│   └── tests.py             # 10 test cases (5 required + 5 bonus)
├── entrypoint.sh            # Docker entrypoint: migrations + superuser + gunicorn
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Environment Variables

Copy `.env.example` → `.env` and adjust values:

| Variable | Description | Example |
|----------|-------------|---------|
| `DEBUG` | Enable debug mode | `True` |
| `SECRET_KEY` | Django secret key | `your-secret-key` |
| `DATABASE_URL` | PostgreSQL connection URL | `postgres://user:pass@db:5432/taskmanager` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1` |
| `DJANGO_SUPERUSER_USERNAME` | Auto-created admin username | `admin` |
| `DJANGO_SUPERUSER_EMAIL` | Auto-created admin email | `admin@example.com` |
| `DJANGO_SUPERUSER_PASSWORD` | Auto-created admin password | `adminpass123` |

---

## Quick Start — Docker (Recommended)

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd task_manager

# 2. Set up environment
cp .env.example .env

# 3. Build and start all services
docker-compose up --build
```

On startup, the entrypoint script automatically:
1. Runs `migrate --noinput`
2. Collects static files
3. Creates a superuser (idempotent — skips if already exists)
4. Launches Gunicorn on `http://localhost:8000`

Credentials are printed to the console on first boot.

> **Swagger UI:** [http://localhost:8000/api/docs/](http://localhost:8000/api/docs/)
> **Admin panel:** [http://localhost:8000/admin/](http://localhost:8000/admin/)

---

## Local Development Setup

```bash
# 1. Activate the virtual environment
source ../venv/bin/activate   # or your venv path

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
cp .env.example .env
# Edit .env: set DATABASE_URL to your local postgres

# 4. Run migrations
python manage.py migrate

# 5. Create a superuser (optional)
python manage.py createsuperuser

# 6. Run dev server
python manage.py runserver
```

---

## Running Tests

```bash
# With venv activated
python manage.py test tasks.tests

# Verbose output
python manage.py test tasks.tests --verbosity=2
```

Expected: **10 tests pass** (5 required + 5 bonus).

| # | Test | Type |
|---|------|------|
| 1 | Create task (authenticated) → 201 | Required |
| 2 | List tasks with status filter | Required |
| 3 | Mark task complete via `/complete/` action | Required |
| 4 | Unauthenticated request → 401 | Required |
| 5 | User cannot delete another user's task → 403 | Required |
| 6 | User cannot edit another user's task → 403 | Bonus |
| 7 | Stats endpoint returns aggregated counts | Bonus |
| 8 | User cannot complete another user's task → 403 | Bonus |
| 9 | Create task with past `due_date` → 400 | Bonus |
| 10 | Soft-delete hides task from list but keeps DB row | Bonus |

---

## API Reference

### Authentication

All task endpoints require a `Bearer` token in the `Authorization` header.

#### Get Token
```http
POST /api/auth/token/
Content-Type: application/json

{"username": "alice", "password": "pass1234"}
```

#### Refresh Token
```http
POST /api/auth/token/refresh/
Content-Type: application/json

{"refresh": "<refresh_token>"}
```

---

### Tasks

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/tasks/` | List tasks (filter + order + paginate) |
| `POST` | `/api/tasks/` | Create a task (auto-assigned to request user) |
| `GET` | `/api/tasks/{id}/` | Retrieve a task |
| `PUT` | `/api/tasks/{id}/` | Full update |
| `PATCH` | `/api/tasks/{id}/` | Partial update |
| `DELETE` | `/api/tasks/{id}/` | Soft-delete a task → 204 |
| `POST` | `/api/tasks/{id}/complete/` | Mark task as DONE |
| `GET` | `/api/tasks/stats/` | Task counts by status *(bonus)* |

#### Filter & Ordering Parameters

| Parameter | Type | Example |
|-----------|------|---------|
| `status` | enum | `?status=TODO` |
| `priority` | enum | `?priority=HIGH` |
| `assigned_to` | int (user ID) | `?assigned_to=1` |
| `due_date_before` | date | `?due_date_before=2025-12-31` |
| `due_date_after` | date | `?due_date_after=2025-01-01` |
| `ordering` | field | `?ordering=-created_at` |
| `search` | string | `?search=meeting` |
| `page` | int | `?page=2` |

---

### Interactive API Docs (Bonus)

Swagger UI: [http://localhost:8000/api/docs/](http://localhost:8000/api/docs/)

---

## Key Design Decisions

### Service Layer
Business logic has been extracted from views into `tasks/services.py`. Views act as thin HTTP adapters — they parse requests, call services, and return responses. No ORM queries or domain rules live in views.

```
Request → View → Service → Model → DB
```

### Soft Delete
`DELETE /api/tasks/{id}/` does **not** remove the database row. Instead it sets `is_deleted = True`. The default `SoftDeleteManager` transparently excludes soft-deleted tasks from all API queries.

| Manager | Scope |
|---------|-------|
| `Task.objects` | Active tasks only (default) |
| `Task.all_objects` | All tasks including soft-deleted |

Hard-delete is available to admins via the Django Admin panel using the "Permanently delete selected tasks" action.

### Ownership & Permissions
All task endpoints enforce two layers of access control:
- **`IsAuthenticated`** — rejects unauthenticated requests (401)
- **`IsOwner`** — rejects requests from users who don't own the task (403)

Query scoping in `get_task_queryset()` ensures users only ever see their own tasks in list views.

---

## HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 201 | Task created |
| 204 | Task deleted (soft) |
| 400 | Validation error (e.g. past due_date) |
| 401 | Not authenticated |
| 403 | Forbidden (not your task) |
| 404 | Task not found |

---

## What I'd Do With More Time

- Rate limiting on auth endpoints
- Email notifications when a task is assigned
- Task history / audit log
- Celery for async deadline reminders
- Role-based access (admin can see all tasks)
- Restore endpoint: `POST /api/tasks/{id}/restore/` to un-soft-delete
