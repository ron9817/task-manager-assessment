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
| Server | Gunicorn |
| Docs | drf-spectacular (Swagger UI) |

---

## Environment Variables

Copy `.env.example` → `.env` and adjust values:

| Variable | Description | Example |
|----------|-------------|---------|
| `DEBUG` | Enable debug mode | `True` |
| `SECRET_KEY` | Django secret key | `your-secret-key` |
| `DATABASE_URL` | PostgreSQL connection URL | `postgres://user:pass@db:5432/taskmanager` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1` |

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

# 4. The API is now available at http://localhost:8000
```

> Migrations run automatically before Gunicorn starts.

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

Expected: **7 tests pass** (5 required + 2 bonus).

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
| `POST` | `/api/tasks/` | Create a task |
| `GET` | `/api/tasks/{id}/` | Retrieve a task |
| `PUT` | `/api/tasks/{id}/` | Full update |
| `PATCH` | `/api/tasks/{id}/` | Partial update |
| `DELETE` | `/api/tasks/{id}/` | Delete a task (204) |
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

## HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 201 | Task created |
| 204 | Task deleted |
| 400 | Validation error |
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
