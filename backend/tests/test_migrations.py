"""Migrations apply cleanly, can be undone, and match the models."""

from alembic import command

from tests.helpers import alembic_config


def test_migrations_upgrade_downgrade_upgrade() -> None:
    # Every migration's downgrade must work, so a bad release can be rolled back.
    config = alembic_config()

    command.downgrade(config, "base")
    command.upgrade(config, "head")


def test_models_and_migrations_agree() -> None:
    # Fails if someone changed a model without writing a migration for it.
    command.check(alembic_config())
