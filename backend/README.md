# Margin backend

FastAPI API for Margin. Python 3.12, managed with [uv](https://docs.astral.sh/uv/).

```bash
cd backend
uv sync                      # install dependencies into .venv (first time, and after pulling)
uv run uvicorn app.main:create_app --factory --reload   # http://localhost:8000/api/docs

uv run ruff format .         # format
uv run ruff check .          # lint
uv run mypy app tests        # types
uv run pytest --cov          # tests with coverage
```

Add a dependency with `uv add <package>` (or `uv add --dev <package>` for tools). Never `pip install`.

## Layout

```
backend/
├── app/
│   ├── main.py              create_app(): builds the FastAPI app
│   └── core/                shared infrastructure, no business logic
│       ├── config.py        settings in layers (base.yaml → <APP_ENV>.yaml → env vars)
│       ├── logging.py       structured logs (structlog)
│       ├── request_context.py  request IDs, access log, last-resort 500 handler
│       ├── errors.py        AppError and the one error format
│       └── health.py        GET /api/health
├── config/                  YAML settings per environment (no secrets)
└── tests/                   black-box tests over HTTP
```

Business modules (`app/modules/…`) arrive in later releases; see `docs/architecture.md`.
