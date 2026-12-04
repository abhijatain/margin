# Margin backend

FastAPI API for Margin. Python 3.12, managed with [uv](https://docs.astral.sh/uv/).

## First-time setup: a local Postgres

The app and the tests need Postgres. Easiest with Docker (Docker Desktop with WSL integration, or Docker Engine inside WSL):

```bash
docker run -d --name margin-postgres --restart unless-stopped \
  -e POSTGRES_USER=margin -e POSTGRES_PASSWORD=margin -e POSTGRES_DB=margin \
  -p 5432:5432 -v margin-pgdata:/var/lib/postgresql postgres:18
docker exec margin-postgres createdb -U margin margin_test    # database for tests
```

These credentials only work on your own machine and match `config/local.yaml` and `config/test.yaml`. A later PR replaces this with `docker compose up`.

## Tell the app it's on your laptop

Without `APP_ENV`, the app assumes **production** (safe defaults, no local database). Set it once in your shell:

```bash
echo 'export APP_ENV=local' >> ~/.zshrc && source ~/.zshrc
```

## Everyday commands

```bash
cd backend
uv sync                      # install dependencies into .venv (first time, and after pulling)
uv run uvicorn app.main:create_app --factory --reload   # http://localhost:8000/api/docs

uv run ruff format .         # format
uv run ruff check .          # lint
uv run mypy app tests migrations   # types
uv run pytest --cov          # tests with coverage (needs Postgres running)

uv run alembic upgrade head                                  # apply migrations to your local database
uv run alembic revision --autogenerate -m "add tasks table"  # write a migration after changing models
```

Add a dependency with `uv add <package>` (or `uv add --dev <package>` for tools). Never `pip install`.

## Layout

```
backend/
├── app/
│   ├── main.py              create_app(): builds the FastAPI app
│   ├── models.py            imports every module's tables (for Alembic)
│   └── core/                shared infrastructure, no business logic
│       ├── config.py        settings in layers (base.yaml → <APP_ENV>.yaml → env vars)
│       ├── logging.py       structured logs (structlog)
│       ├── request_context.py  request IDs, access log, last-resort 500 handler
│       ├── errors.py        AppError and the one error format
│       ├── db.py            engine, one transaction per request, Base class for tables
│       └── health.py        GET /api/health
├── migrations/              Alembic migrations (never edit one already merged)
├── alembic.ini
├── config/                  YAML settings per environment (no secrets)
└── tests/                   black-box tests over HTTP
```

Business modules (`app/modules/…`) arrive in later releases; see `docs/architecture.md`.
