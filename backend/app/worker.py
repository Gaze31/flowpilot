"""The worker process: takes runs off the queue and executes them.

Start it with: python -m app.worker
If a worker dies mid-run, the run id stays on the processing list and the reaper requeues it.
"""

import asyncio
import logging
from datetime import UTC, datetime

from app.db.session import SessionLocal
from app.engine.executor import execute_run
from app.engine.providers import plug_in_providers
from app.engine.queue import ack_run, dequeue_run
from app.engine.secrets import load_secrets, redact
from app.models import Run, RunStatus

log = logging.getLogger("flowpilot.worker")


async def mark_crashed(db, run_id, exc: Exception) -> None:
    """Save a crashed run as FAILED, so it is not left RUNNING forever."""
    await db.rollback()
    run = await db.get(Run, run_id)
    if run is not None and run.status not in (RunStatus.SUCCEEDED, RunStatus.FAILED):
        run.status = RunStatus.FAILED
        run.error = redact(f"crashed: {type(exc).__name__}: {exc}", load_secrets())
        run.finished_at = datetime.now(UTC)
        await db.commit()


async def process_one(timeout: int = 5) -> bool:
    """Take one run from the queue and execute it. Returns True if a run was processed."""
    # take the run_id frm queue
    run_id = await dequeue_run(timeout)
    if run_id is None:
        log.info("no runs in queue, waiting...")
        return False

    async with SessionLocal() as db:
        try:
            log.info("starting run %s", run_id)
            await execute_run(db, run_id)
            log.info("finished run %s", run_id)
        except Exception as exc:
            log.exception("run %s crashed", run_id)
            await mark_crashed(db, run_id, exc)
        finally:
            await ack_run(run_id)

    return True


async def main() -> None:
    """Loop forever."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    plug_in_providers()
    log.info("worker started, waiting for runs")
    while True:
        await process_one()


if __name__ == "__main__":
    asyncio.run(main())
