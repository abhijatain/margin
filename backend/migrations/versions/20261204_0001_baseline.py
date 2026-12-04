"""baseline

Revision ID: 0001
Revises:
Create Date: 2026-12-04 15:21:57.910968+00:00

The starting point: no tables yet. Every later migration builds on this one.
Running it creates Alembic's own `alembic_version` table, which records which
migrations a database has had.
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
