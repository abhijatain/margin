"""Data lineage (ADR 0006): links, walking them both ways, and append-only rules."""

import uuid

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.lineage import (
    Edge,
    LineageLink,
    Ref,
    Relation,
    allow_rewrite,
    downstream,
    link,
    upstream,
)

pytestmark = pytest.mark.anyio

BUSINESS = uuid.uuid4()
OTHER_BUSINESS = uuid.uuid4()


def ref(kind: str) -> Ref:
    return Ref(kind, uuid.uuid4())


async def _build_chain(session: AsyncSession) -> dict[str, Ref]:
    """source → data_version → analysis_run → analysis_result → cause → task."""
    items = {
        name: ref(name)
        for name in ("source", "data_version", "analysis_run", "analysis_result", "cause", "task")
    }
    edges = [
        ("source", Relation.PRODUCED, "data_version"),
        ("data_version", Relation.USED_BY, "analysis_run"),
        ("analysis_run", Relation.PRODUCED, "analysis_result"),
        ("analysis_result", Relation.EVIDENCE_FOR, "cause"),
        ("cause", Relation.ADDRESSED_BY, "task"),
    ]
    for source, relation, target in edges:
        await link(
            session,
            business_id=BUSINESS,
            source=items[source],
            relation=relation,
            target=items[target],
        )
    await session.commit()
    return items


async def test_link_is_stored(session: AsyncSession) -> None:
    run, result = ref("analysis_run"), ref("analysis_result")

    await link(session, business_id=BUSINESS, source=run, relation=Relation.PRODUCED, target=result)
    await session.commit()

    stored = (await session.execute(select(LineageLink))).scalar_one()
    assert (stored.from_type, stored.from_id) == run
    assert stored.relation == "produced"
    assert (stored.to_type, stored.to_id) == result
    assert stored.business_id == BUSINESS


async def test_same_link_twice_is_stored_once(session: AsyncSession) -> None:
    # A retried job may record the same link again; that must not duplicate it.
    run, result = ref("analysis_run"), ref("analysis_result")
    for _ in range(2):
        await link(
            session, business_id=BUSINESS, source=run, relation=Relation.PRODUCED, target=result
        )
    await session.commit()

    assert (await session.execute(select(func.count()).select_from(LineageLink))).scalar() == 1


async def test_downstream_finds_everything_built_on_an_upload(session: AsyncSession) -> None:
    # "This upload had wrong dates: what did it affect?"
    items = await _build_chain(session)

    affected = await downstream(session, BUSINESS, items["source"])

    assert {edge.target for edge in affected} == {
        items["data_version"],
        items["analysis_run"],
        items["analysis_result"],
        items["cause"],
        items["task"],
    }


async def test_upstream_explains_where_a_task_came_from(session: AsyncSession) -> None:
    # "Why did you recommend this task?"
    items = await _build_chain(session)

    reasons = await upstream(session, BUSINESS, items["task"])

    assert {edge.source for edge in reasons} == {
        items["cause"],
        items["analysis_result"],
        items["analysis_run"],
        items["data_version"],
        items["source"],
    }
    assert Edge(items["analysis_result"], Relation.EVIDENCE_FOR, items["cause"]) in reasons


async def test_walks_start_from_the_middle_too(session: AsyncSession) -> None:
    items = await _build_chain(session)

    before_run = await upstream(session, BUSINESS, items["analysis_run"])
    after_run = await downstream(session, BUSINESS, items["analysis_run"])

    assert {edge.source for edge in before_run} == {items["source"], items["data_version"]}
    assert {edge.target for edge in after_run} == {
        items["analysis_result"],
        items["cause"],
        items["task"],
    }


async def test_walks_never_cross_into_another_business(session: AsyncSession) -> None:
    shared, theirs = ref("data_version"), ref("analysis_run")
    await link(
        session,
        business_id=OTHER_BUSINESS,
        source=shared,
        relation=Relation.USED_BY,
        target=theirs,
    )
    await session.commit()

    assert await downstream(session, BUSINESS, shared) == set()
    assert await downstream(session, OTHER_BUSINESS, shared) != set()


async def test_cycles_do_not_loop_forever(session: AsyncSession) -> None:
    a, b = ref("record"), ref("record")
    await link(session, business_id=BUSINESS, source=a, relation=Relation.REPLACED_BY, target=b)
    await link(session, business_id=BUSINESS, source=b, relation=Relation.REPLACED_BY, target=a)
    await session.commit()

    assert len(await downstream(session, BUSINESS, a)) == 2


@pytest.mark.parametrize("bad_type", ["", "Analysis Run", "run;drop", "x" * 41, "9lives"])
async def test_item_types_must_be_short_snake_case(session: AsyncSession, bad_type: str) -> None:
    with pytest.raises(ValueError, match="snake_case"):
        await link(
            session,
            business_id=BUSINESS,
            source=Ref(bad_type, uuid.uuid4()),
            relation=Relation.USED_BY,
            target=ref("analysis_run"),
        )


@pytest.mark.parametrize(
    "statement",
    ["UPDATE lineage_links SET relation = 'produced'", "DELETE FROM lineage_links"],
)
async def test_links_cannot_be_changed_or_deleted(session: AsyncSession, statement: str) -> None:
    await _build_chain(session)

    with pytest.raises(DBAPIError, match="append-only"):
        await session.execute(text(statement))


async def test_rewrite_is_allowed_only_inside_an_explicit_transaction(
    session: AsyncSession,
) -> None:
    await _build_chain(session)

    # E.g. deleting a business: allowed after allow_rewrite()…
    await allow_rewrite(session)
    await session.execute(text("DELETE FROM lineage_links"))
    await session.commit()
    assert (await session.execute(select(func.count()).select_from(LineageLink))).scalar() == 0

    # …and the permission ends with that transaction.
    await _build_chain(session)
    with pytest.raises(DBAPIError, match="append-only"):
        await session.execute(text("DELETE FROM lineage_links"))
