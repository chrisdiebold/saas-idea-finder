"""The Validation kit's job status on an Idea's Validation page."""

from datetime import UTC, datetime, timedelta

import httpx2
import pytest
from sqlalchemy import func, select, text

from ideafinder.config import load_config
from ideafinder.db.models import Event, ValidationKit, WorkerHeartbeat
from ideafinder.pipeline.review import review
from ideafinder.validation.kits import kit_status
from ideafinder.web.app import app
from ideafinder.worker import defer, reported

pytestmark = pytest.mark.db


@pytest.fixture
async def idea(session, evidence, repo_config_dir):
    await session.execute(text("DELETE FROM procrastinate_jobs"))
    await session.execute(text("DELETE FROM worker_heartbeats"))
    await session.commit()
    ids = [await evidence.signal(None, "kit-0")]
    idea = await evidence.idea(ids, state="inbox", title="Kit")
    await review(session, load_config(repo_config_dir).scoring, idea.id, "working")
    return idea


async def heartbeat(session, minutes_ago: int) -> None:
    session.add(
        WorkerHeartbeat(queue="model", last_seen=datetime.now(UTC) - timedelta(minutes=minutes_ago))
    )
    await session.commit()


async def test_queued_says_whether_a_worker_will_pick_it_up(session, idea):
    assert (await kit_status(session, idea.id)).state is None
    await defer("generate_validation_kit", idea_id=idea.id)
    status = await kit_status(session, idea.id)
    assert status.state == "queued" and status.busy and "isn't running" in status.message
    await heartbeat(session, minutes_ago=0)
    assert "after its current job" in (await kit_status(session, idea.id)).message
    await session.execute(text("UPDATE procrastinate_jobs SET status = 'doing'"))
    await session.commit()
    assert (await kit_status(session, idea.id)).state == "writing"


async def test_a_skip_or_failure_shows_until_a_kit_is_written(session, idea, evidence):
    other = await evidence.idea([await evidence.signal(None, "kit-other")], title="Other")

    @reported("validation", "Validation kit", lambda r: "Validation kit written")
    async def skipped(idea_id: int) -> dict:
        return {"skipped": "can't reach the model server. Start it with: lms server start"}

    # Each request says so, even within the hour a background skip would be kept quiet for.
    await skipped(idea_id=idea.id)
    await skipped(idea_id=idea.id)
    assert await session.scalar(select(func.count()).select_from(Event)) == 2
    status = await kit_status(session, idea.id)
    assert status.state == "problem"
    assert status.message.endswith("lms server start. Nothing was written; try again.")
    assert (await kit_status(session, other.id)).state is None  # not about this Idea

    session.add(ValidationKit(idea_id=idea.id, content={}, model="m"))
    await session.commit()
    assert (await kit_status(session, idea.id)).state is None


async def test_page_follows_the_job_and_does_not_queue_twice(session, idea):
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://t"
    ) as c:
        r = await c.post(f"/ideas/{idea.id}/kit")
        assert httpx2.URL(r.headers["location"]).params["msg"] == "Validation kit queued."
        page = (await c.get(f"/ideas/{idea.id}/validation")).text
        assert f'data-poll="/ideas/{idea.id}/kit/status"' in page
        assert "Write it now" not in page and "model worker isn" in page
        r = await c.post(f"/ideas/{idea.id}/kit")
        assert "already queued" in httpx2.URL(r.headers["location"]).params["msg"]
        jobs = "SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'generate_validation_kit'"
        assert (await session.execute(text(jobs))).scalar() == 1
        status = (await c.get(f"/ideas/{idea.id}/kit/status")).json()
        assert status["state"] == "queued"
