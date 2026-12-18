"""Queueing jobs from the web app, which may run without a worker in its process."""

import pytest
from sqlalchemy import text

from ideafinder.worker import defer

pytestmark = pytest.mark.db


async def test_defer_works_without_a_worker_and_reports_duplicates(session):
    await session.execute(text("DELETE FROM procrastinate_jobs"))
    await session.commit()

    assert await defer("generate_validation_kit", idea_id=1) is True
    assert await defer("rank_ideas", timestamp=1) is True
    assert await defer("rank_ideas", timestamp=2) is False  # one is already waiting

    rows = (
        await session.execute(
            text("SELECT task_name, queue_name, queueing_lock FROM procrastinate_jobs ORDER BY id")
        )
    ).all()
    assert [tuple(r) for r in rows] == [
        ("generate_validation_kit", "model", None),
        ("rank_ideas", "model", "rank_ideas"),
    ]
