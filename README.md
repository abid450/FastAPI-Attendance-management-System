# FastAPI Attendance System

An employee attendance and HR management application built with FastAPI, PostgreSQL, SQLAlchemy, Redis, and Celery. It includes a browser dashboard, a SQLAdmin interface, role-based access control, and scheduled attendance jobs.

## Features

- Employee registration, email OTP verification, JWT login, and token refresh.
- Employee, department, designation, branch, role, and permission management.
- Check-in/check-out records with work duration displayed in hours and minutes.
- Bangladesh office policy: 9:30 AM late threshold, 6:00 PM close, and Friday/Saturday weekly off.
- Email reminder at 9:31 AM for employees who have not checked in; late check-ins also trigger an email.
- Automatic absent records at 6:01 PM for eligible employees without a check-in.
- Admin attendance log with employee ID/code, name, or email search and pagination.
- Employee directory sorted by newest join date, with search and pagination.
- Audit log and monthly attendance summary.

## Stack

- Python 3.12+, FastAPI, Pydantic, SQLAlchemy async, Alembic
- PostgreSQL 16, Redis 7, RabbitMQ 3.13
- Celery worker, Celery Beat, Flower
- Static HTML/CSS/JavaScript frontend

## Quick Start with Docker Compose

1. Copy `.env.example` to `.env` and replace every placeholder, especially passwords, SMTP credentials, `SECRET_KEY`, and Flower credentials.
2. Build and start the services:

   ```bash
   docker compose up -d --build
   ```

   The API container applies Alembic migrations before starting the application.

3. Create the first administrator:

   ```bash
   docker compose exec api python -m app.cli create-admin
   ```

4. Open the frontend at `http://localhost:5501`, API documentation at `http://localhost:8000/docs`, SQLAdmin at `http://localhost:8000/admin`, and Flower at `http://localhost:5555`.

Stop the services with `docker compose down`. Named database and broker volumes are retained. `docker compose down -v` deletes those volumes and their data.

## Local Development

Install Python 3.12 and [uv](https://docs.astral.sh/uv/), then configure `.env` with host-accessible PostgreSQL, Redis, RabbitMQ, and SMTP values.

```bash
uv sync --group dev
uv run alembic upgrade head
uv run python -m app.cli create-admin
uv run uvicorn main:app --reload
```

Run the frontend separately, for example:

```bash
python -m http.server 5501 --directory frontend
```

Run automated checks with `uv run pytest`.

## Configuration

`.env.example` lists the required settings. Compose overrides the service hostnames for PostgreSQL, Redis, and RabbitMQ. The API derives database, Redis, and Celery connection URLs from the corresponding host and credential settings unless explicit URLs are supplied.

Generate a strong application secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Set `CORS_ORIGINS` as a JSON array of exact frontend origins, for example `["http://localhost:5501"]`. Add only trusted origins. SMTP settings must be valid for OTP and attendance email delivery.

## Attendance Schedule

All attendance policy times use `Asia/Dhaka`. A check-in after 9:30 AM is recorded as late. Celery Beat queues a missing-check-in email at 9:31 AM and creates absent records after 6:00 PM. Friday and Saturday are excluded from both scheduled actions and attendance check-in. A late employee who checks in after the reminder still receives the late-check-in email.

Celery Beat and a Celery worker must both be running for scheduled emails and absence processing. Email delivery also depends on valid SMTP settings.

## API Overview

All API routes are under `/api/v1`.

| Route group | Purpose |
| --- | --- |
| `/auth` | Registration, OTP verification, login, refresh, logout |
| `/users` | Current profile and role assignment |
| `/employees` | Employee directory and employee profile management |
| `/attendance` | Check-in/out, personal history, admin summaries and attendance log |
| `/departments`, `/designations`, `/branches` | Organization structure |
| `/roles`, `/permissions`, `/audit-logs` | RBAC and audit history |

Send API access tokens using `Authorization: Bearer <access_token>`. Company-wide attendance routes require an administrator account. The SQLAdmin interface permits active, verified administrators and HR users.

## Project Structure

```text
app/api/v1/routers/  Versioned API endpoints
app/schemas/         Pydantic request and response schemas
app/services/        Business logic
app/models/          SQLAlchemy models
app/admin/           SQLAdmin authentication and views
alembic/versions/    Database migrations
task/                Celery app and background tasks
frontend/            Static dashboard and login pages
tests/               Pytest test suite
```

Add new application code under `app/`. Root `auth.py`, `schemas.py`, and `models.py` are compatibility modules.

## Security Notes

- Keep `.env` local and untracked. Never commit real credentials, tokens, private keys, database dumps, or production employee data.
- Replace all example credentials before running the stack. Use HTTPS and trusted CORS origins when deploying outside local development.
- The frontend stores bearer tokens in browser `localStorage`; protect the frontend origin against cross-site scripting and serve it over HTTPS in production.
- Login currently has no application-level brute-force throttling. Put a rate-limiting reverse proxy or gateway in front of public deployments, or add a dedicated rate limiter before exposing the login endpoint to the internet.
- Restrict API and admin ports at the firewall in production. PostgreSQL and Redis are not published by the Compose file; Flower and RabbitMQ management are bound to localhost.

## Migrations

Create schema changes as reviewed Alembic revisions and apply them with:

```bash
uv run alembic upgrade head
```

Do not rely on SQLAlchemy `create_all()` to update an existing database.
