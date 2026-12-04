"""Alembic environment: how migrations connect to the database.

The URL comes from the app's own settings (base.yaml → <APP_ENV>.yaml →
DATABASE_URL), so migrations always target the same database as the app.
Tests pass a URL explicitly through ``config.attributes["database_url"]``.

Migrations run synchronously; psycopg 3 handles both sync and async with the
same ``postgresql+psycopg://`` URL.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  # registers every module's tables on Base.metadata
from app.core.config import get_settings
from app.core.db import Base

config = context.config

# Only set up logging from alembic.ini when run from the command line; inside
# tests or the app, logging is already configured.
if config.config_file_name is not None and not config.attributes.get("skip_logging"):
    fileConfig(config.config_file_name)

# What the models say the database should look like. `alembic revision
# --autogenerate` and `alembic check` compare the real database against this.
target_metadata = Base.metadata


def _database_url() -> str:
    url = config.attributes.get("database_url")
    if isinstance(url, str):
        return url
    return get_settings().database_url.get_secret_value()


def run_migrations_offline() -> None:
    """`alembic upgrade head --sql`: print the SQL instead of running it (for review)."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # NullPool: open one connection, use it, close it. No pool needed for a one-off run.
    engine = create_engine(_database_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # Also detect column type changes (e.g. String(50) → String(100)).
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
