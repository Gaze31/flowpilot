from app.engine.queue import enqueue_run, processing_name
from app.models import Run, RunStatus, Workflow
from app.worker import process_one


async def test_crashed_run_is_marked_failed(db, fresh_db_and_redis):
    bad_node = {"id": "a", "type": "no.such.node", "config": {}}
    workflow = Workflow(name="bad", graph={"nodes": [bad_node], "edges": []})
    db.add(workflow)
    await db.flush()

    run = Run(workflow_id=workflow.id)
    db.add(run)
    await db.commit()

    await enqueue_run(run.id)
    await process_one(timeout=1)

    await db.refresh(run)
    assert run.status == RunStatus.FAILED
    assert await fresh_db_and_redis.llen(processing_name()) == 0
