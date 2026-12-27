"""Start a run and read run history. Starting a run needs the API key; reading is public.

POST /workflows/{id}/runs
  1. checks the graph has a valid order  -> topological_sort() (422 if there's a cycle)
  2. creates a Run row with status=queued
  3. puts its id on the Redis queue      -> enqueue_run()
  4. replies 202 straight away. The worker does the slow part later.
"""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import is_owner, require_api_key
from app.api.workflows import get_visible_workflow, get_workflow_or_404
from app.db.session import get_db
from app.engine import queue
from app.engine.graph import topological_sort
from app.errors import NotFound
from app.models import Run, RunStatus
from app.schemas import RunDetail, RunOut

router = APIRouter(tags=["runs"])


@router.post(
    "/workflows/{workflow_id}/runs",
    response_model=RunOut,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_api_key)],
)
async def start_run(workflow_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    wf = await get_workflow_or_404(db, workflow_id)
    topological_sort(wf.graph)  # raises CycleError -> 422 before anything is queued
    run = Run(workflow_id=wf.id, trigger="manual")
    db.add(run)
    await db.commit()  # commit FIRST: a worker can take the id off the queue within milliseconds
    await db.refresh(run)
    try:
        await queue.enqueue_run(run.id)
    except Exception:
        # Saved but never queued: mark it failed instead of leaving it "queued" forever
        run.status = RunStatus.FAILED
        run.error = "could not put the run on the queue"
        await db.commit()
        raise
    return run


@router.get("/workflows/{workflow_id}/runs", response_model=list[RunOut])
async def list_runs(workflow_id: uuid.UUID, db: AsyncSession = Depends(get_db), owner: bool = Depends(is_owner)):
    await get_visible_workflow(db, workflow_id, owner)
    result = await db.scalars(select(Run).where(Run.workflow_id == workflow_id).order_by(Run.created_at.desc()).limit(50))
    return result.all()


@router.get("/runs/{run_id}", response_model=RunDetail)
async def get_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db), owner: bool = Depends(is_owner)):
    run = await db.scalar(select(Run).where(Run.id == run_id).options(selectinload(Run.steps)))
    if run is None:
        raise NotFound("run not found")
    await get_visible_workflow(db, run.workflow_id, owner)
    return run
