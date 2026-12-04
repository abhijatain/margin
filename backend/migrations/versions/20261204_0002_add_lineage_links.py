"""add lineage links

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-04 15:53:16.798541+00:00

Creates `lineage_links` (ADR 0006) and a reusable trigger function that makes
a table append-only: rows can be inserted but not updated or deleted, unless
the transaction has run `SET LOCAL margin.allow_rewrite = 'on'` (used only when
deleting personal data).

Rules: never edit a migration once it's merged into develop; write a new one.
Every upgrade needs a working downgrade (tests run both).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Reused by every append-only table (canonical records arrive in v0.4).
APPEND_ONLY_FUNCTION = """
CREATE FUNCTION margin_append_only() RETURNS trigger AS $$
BEGIN
    IF coalesce(current_setting('margin.allow_rewrite', true), '') = 'on' THEN
        RETURN coalesce(NEW, OLD);
    END IF;
    RAISE EXCEPTION '% is append-only: rows cannot be changed or deleted', TG_TABLE_NAME
        USING HINT = 'Insert a new row instead. '
                     'Deleting personal data? Call allow_rewrite() first.';
END;
$$ LANGUAGE plpgsql;
"""


def upgrade() -> None:
    op.create_table(
        "lineage_links",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("business_id", sa.Uuid(), nullable=False),
        sa.Column("from_type", sa.String(length=40), nullable=False),
        sa.Column("from_id", sa.Uuid(), nullable=False),
        sa.Column("relation", sa.String(length=20), nullable=False),
        sa.Column("to_type", sa.String(length=40), nullable=False),
        sa.Column("to_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "relation IN ('produced', 'used_by', 'evidence_for', 'addressed_by', 'tested_by', "
            "'replaced_by')",
            name=op.f("ck_lineage_links_relation_known"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lineage_links")),
        sa.UniqueConstraint(
            "business_id",
            "from_type",
            "from_id",
            "relation",
            "to_type",
            "to_id",
            name="uq_lineage_links_edge",
        ),
    )
    op.create_index(
        "ix_lineage_links_from", "lineage_links", ["business_id", "from_type", "from_id"]
    )
    op.create_index("ix_lineage_links_to", "lineage_links", ["business_id", "to_type", "to_id"])

    op.execute(APPEND_ONLY_FUNCTION)
    op.execute(
        "CREATE TRIGGER lineage_links_append_only "
        "BEFORE UPDATE OR DELETE ON lineage_links "
        "FOR EACH ROW EXECUTE FUNCTION margin_append_only()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER lineage_links_append_only ON lineage_links")
    op.execute("DROP FUNCTION margin_append_only()")
    op.drop_index("ix_lineage_links_to", table_name="lineage_links")
    op.drop_index("ix_lineage_links_from", table_name="lineage_links")
    op.drop_table("lineage_links")
