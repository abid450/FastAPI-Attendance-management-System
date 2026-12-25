# Repository Guidelines

## Project Structure & Module Organization

The FastAPI entry point is `main.py`. Versioned endpoints live under `app/api/v1/routers/`; request/response schemas and business services live in `app/schemas/` and `app/services/`. SQLAlchemy entities are in `app/models/`; SQLAdmin configuration is in `app/admin/`. Alembic revisions belong in `alembic/versions/`. Celery setup/tasks are in `task/`, static pages in `frontend/`, and automated checks in `tests/`. Root `auth.py`, `schemas.py`, and `models.py` are compatibility imports; add new code to `app/`.

## Build, Test, and Development Commands

- `uv sync` installs dependencies declared by `pyproject.toml` and `uv.lock`.
- `uv run alembic upgrade head` applies database migrations.
- `uv run uvicorn main:app --reload` starts the API locally at `http://127.0.0.1:8000` after migrations.
- `docker compose up --build` builds and starts the API, PostgreSQL, Redis, RabbitMQ, Celery worker, beat scheduler, and Flower. Configure required values in a local `.env` first; never commit secrets.
- `uv run pytest` runs the automated tests.

## Coding Style & Naming Conventions

Use Python 3.12+, four spaces for indentation, `snake_case` for modules, functions, and variables, and `PascalCase` for classes. Keep API request and response shapes in Pydantic schemas and database entities in model modules. Follow nearby code patterns; no formatter or linter is configured in the repository.

## Testing Guidelines

Use `pytest`; name test files `test_*.py` under `tests/`. Cover schema validation, authorization, attendance rules, and database changes. Run `uv run pytest` before submitting.

## Commit & Pull Request Guidelines

The available Git history has one commit (`deployment`), so it does not establish a message convention. Use short, imperative commit subjects that describe the change (for example, `Add employee lookup endpoint`). Pull requests should explain the behavior change, list any configuration or migration steps, link related issues when applicable, and include screenshots for frontend changes.

## Security & Configuration

Keep credentials in an untracked `.env` file and provide safe example values through `.env.example` when documenting configuration. Do not commit tokens, passwords, private keys, or production data. Review database migrations and service exposure settings before deployment.
