"""A run must be committed BEFORE its id goes on the queue, or a fast worker may not find it."""

from app.db.session import SessionLocal
from app.engine import queue
from app.models import Run
from tests.test_runs_api import create


async def test_run_is_committed_before_it_is_queued(client, monkeypatch):
    seen = []
    real_enqueue = queue.enqueue_run

    async def checking_enqueue(run_id):
        async with SessionLocal() as other_connection:
            seen.append(await other_connection.get(Run, run_id))
        await real_enqueue(run_id)

    monkeypatch.setattr(queue, "enqueue_run", checking_enqueue)
    wf_id = await create(client)
    r = await client.post(f"/workflows/{wf_id}/runs")
    assert r.status_code == 202
    assert seen and seen[0] is not None, "the run was queued before it was committed"
