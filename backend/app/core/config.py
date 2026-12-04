"""Application settings, loaded in layers.

Later layers override earlier ones:

1. defaults in the ``Settings`` class below
2. ``config/base.yaml``: shared by every environment
3. ``config/<APP_ENV>.yaml``: ``local``, ``test``, ``staging`` or ``production``
4. environment variables: secrets and anything set per server

Secrets must only ever come from environment variables (layer 4) and must be
typed as ``SecretStr`` so they print as ``**********`` and can't leak into logs.
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

# backend/config/, next to the app/ package. Tests point CONFIG_DIR elsewhere.
DEFAULT_CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"

AppEnv = Literal["local", "test", "staging", "production"]


def _config_dir() -> Path:
    return Path(os.environ.get("CONFIG_DIR", DEFAULT_CONFIG_DIR))


def _app_env() -> str:
    # APP_ENV picks which YAML file to load, so it has to be read before the
    # Settings object exists. It is validated again as a normal field below.
    # Defaults to "production", the safest choice: a server that forgets to set
    # APP_ENV must never start with laptop settings (debug on, local database).
    # On your own machine, set APP_ENV=local (see backend/README.md).
    return os.environ.get("APP_ENV", "production")


class Settings(BaseSettings):
    """Every setting the backend reads. Add new ones here, never ``os.environ`` in code."""

    model_config = SettingsConfigDict(
        # Ignore unknown environment variables: the server has plenty of its own.
        extra="ignore",
        frozen=True,
    )

    app_name: str = "Margin"
    app_env: AppEnv = "production"
    debug: bool = False

    # Logging: JSON lines in staging/production (machine-readable), pretty
    # console output on a laptop.
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_json: bool = True

    # Database. The URL contains the password, so it's a SecretStr and has no
    # default: staging/production must set DATABASE_URL, or the app won't start.
    database_url: SecretStr
    db_pool_size: int = 5
    db_connect_timeout_seconds: int = 3
    # Postgres cancels any single query running longer than this, so one slow
    # or stuck query can't hold a connection (and a user's request) forever.
    db_statement_timeout_ms: int = 30_000
    db_echo: bool = False  # log every SQL statement (very noisy; local debugging only)

    # Git commit of the running build. Set by the Docker build; saved with
    # every analysis run for lineage (ADR 0006).
    git_sha: str = "unknown"

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # Sources listed first win. So: explicit arguments (used in tests),
        # then environment variables, then <APP_ENV>.yaml, then base.yaml.
        config_dir = _config_dir()
        return (
            init_settings,
            env_settings,
            YamlConfigSettingsSource(settings_cls, yaml_file=config_dir / f"{_app_env()}.yaml"),
            YamlConfigSettingsSource(settings_cls, yaml_file=config_dir / "base.yaml"),
        )

    @classmethod
    def load(cls) -> "Settings":
        """Read settings from the YAML files and environment variables.

        Use this instead of ``Settings()``. Required fields such as
        ``database_url`` come from files or the environment, which type
        checkers can't see, so the one ignore comment lives here.
        """
        return cls()  # pyright: ignore[reportCallIssue]


@lru_cache
def get_settings() -> Settings:
    """The process-wide settings, read once. Tests build their own ``Settings`` instead."""
    return Settings.load()
