"""Data lineage: which things were made from which (ADR 0006).

Every analysis run, AI step and decision records where it came from, as a
link between two items. Links always point **the way information flows**:
from the thing that was used to the thing made from it::

    source ──produced──▶ data_version ──used_by──▶ analysis_run ──produced──▶ analysis_result
    analysis_result ──evidence_for──▶ diagnosis_cause ──addressed_by──▶ task ──tested_by──▶ test

Because every link points the same way, we can answer both questions:

- **upstream** ("why did you recommend this?"): walk links backwards to the data;
- **downstream** ("this upload was wrong; what did it affect?"): walk forwards.

Rules:

- Write links with ``link()`` in the **same transaction** as the item they
  describe, so an item never exists without its lineage (or vice versa).
- Links are **never edited or deleted**. A database trigger enforces this.
  The only exception is deleting personal data (a business leaving, or a
  customer asking to be forgotten); that code calls ``allow_rewrite()`` first.
"""

import re
import uuid
from enum import StrEnum
from typing import NamedTuple

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin


class Relation(StrEnum):
    """Read a link as "<from> <relation> <to>". The `from` side always came first."""

    PRODUCED = "produced"  # a source produced a data version; a run produced a result
    USED_BY = "used_by"  # a data version was used by an analysis run or AI step
    EVIDENCE_FOR = "evidence_for"  # a result is evidence for a diagnosis cause
    ADDRESSED_BY = "addressed_by"  # a cause is addressed by a task
    TESTED_BY = "tested_by"  # a task is tested by a test
    REPLACED_BY = "replaced_by"  # an old record version was replaced by a newer one


class Ref(NamedTuple):
    """A pointer to any item: its kind (e.g. "analysis_run") and its ID."""

    type: str
    id: uuid.UUID


# Item types are short snake_case words, e.g. "data_version", "analysis_run".
_VALID_TYPE = re.compile(r"^[a-z][a-z_]{0,39}$")

# Postgres setting that, inside one transaction, permits rewriting lineage rows.
REWRITE_SETTING = "margin.allow_rewrite"


class LineageLink(IdMixin, CreatedAtMixin, Base):
    """One link: ``from`` --relation--> ``to``, inside one business."""

    __tablename__ = "lineage_links"

    # Every link belongs to exactly one business, so one business can never see
    # another's lineage. The foreign key to `businesses` is added in the
    # migration that creates that table (v0.2).
    business_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    from_type: Mapped[str] = mapped_column(String(40), nullable=False)
    from_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    relation: Mapped[str] = mapped_column(String(20), nullable=False)
    to_type: Mapped[str] = mapped_column(String(40), nullable=False)
    to_id: Mapped[uuid.UUID] = mapped_column(nullable=False)

    __table_args__ = (
        # The same link recorded twice (e.g. a retried job) is stored once.
        UniqueConstraint(
            "business_id",
            "from_type",
            "from_id",
            "relation",
            "to_type",
            "to_id",
            name="uq_lineage_links_edge",
        ),
        CheckConstraint(
            "relation IN (" + ", ".join(f"'{r.value}'" for r in Relation) + ")",
            name="relation_known",
        ),
        # Fast lookups in both directions.
        Index("ix_lineage_links_from", "business_id", "from_type", "from_id"),
        Index("ix_lineage_links_to", "business_id", "to_type", "to_id"),
    )


def _check_ref(ref: Ref) -> None:
    if not _VALID_TYPE.match(ref.type):
        raise ValueError(
            f"Invalid item type {ref.type!r}: use short snake_case, e.g. 'data_version'"
        )


async def link(
    session: AsyncSession,
    *,
    business_id: uuid.UUID,
    source: Ref,
    relation: Relation,
    target: Ref,
) -> None:
    """Record ``source --relation--> target`` (source came first).

    Safe to call twice: duplicates are ignored.
    """
    _check_ref(source)
    _check_ref(target)
    statement = (
        insert(LineageLink)
        .values(
            id=uuid.uuid4(),
            business_id=business_id,
            from_type=source.type,
            from_id=source.id,
            relation=relation.value,
            to_type=target.type,
            to_id=target.id,
        )
        .on_conflict_do_nothing(constraint="uq_lineage_links_edge")
    )
    await session.execute(statement)


class Edge(NamedTuple):
    source: Ref
    relation: Relation
    target: Ref


# Recursive queries: start from one item and follow links until there are no
# more. UNION (not UNION ALL) drops rows already seen, so even a cycle ends.
_UPSTREAM_SQL = text(
    """
    WITH RECURSIVE walk(from_type, from_id, relation, to_type, to_id) AS (
        SELECT from_type, from_id, relation, to_type, to_id
        FROM lineage_links
        WHERE business_id = :business_id AND to_type = :type AND to_id = :id
      UNION
        SELECT l.from_type, l.from_id, l.relation, l.to_type, l.to_id
        FROM lineage_links l
        JOIN walk w ON l.to_type = w.from_type AND l.to_id = w.from_id
        WHERE l.business_id = :business_id
    )
    SELECT * FROM walk
    """
)

_DOWNSTREAM_SQL = text(
    """
    WITH RECURSIVE walk(from_type, from_id, relation, to_type, to_id) AS (
        SELECT from_type, from_id, relation, to_type, to_id
        FROM lineage_links
        WHERE business_id = :business_id AND from_type = :type AND from_id = :id
      UNION
        SELECT l.from_type, l.from_id, l.relation, l.to_type, l.to_id
        FROM lineage_links l
        JOIN walk w ON l.from_type = w.to_type AND l.from_id = w.to_id
        WHERE l.business_id = :business_id
    )
    SELECT * FROM walk
    """
)


async def _walk(
    session: AsyncSession, query: object, business_id: uuid.UUID, start: Ref
) -> set[Edge]:
    _check_ref(start)
    result = await session.execute(
        query,  # type: ignore[call-overload]  # a TextClause, see the two queries above
        {"business_id": business_id, "type": start.type, "id": start.id},
    )
    return {
        Edge(Ref(row.from_type, row.from_id), Relation(row.relation), Ref(row.to_type, row.to_id))
        for row in result
    }


async def upstream(session: AsyncSession, business_id: uuid.UUID, item: Ref) -> set[Edge]:
    """Everything ``item`` was made from: links leading to it, directly or indirectly."""
    return await _walk(session, _UPSTREAM_SQL, business_id, item)


async def downstream(session: AsyncSession, business_id: uuid.UUID, item: Ref) -> set[Edge]:
    """Everything made from ``item``: links leading away from it, directly or indirectly."""
    return await _walk(session, _DOWNSTREAM_SQL, business_id, item)


async def allow_rewrite(session: AsyncSession) -> None:
    """Permit editing or deleting lineage rows **for the rest of this transaction only**.

    Only for deleting personal data (a business leaving, a customer asking to be
    forgotten). ``SET LOCAL`` ends automatically at commit or rollback.
    """
    await session.execute(text(f"SET LOCAL {REWRITE_SETTING} = 'on'"))
