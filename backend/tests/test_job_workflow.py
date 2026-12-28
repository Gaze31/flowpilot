"""The daily job workflow file, run from start to end with fake jobs, a fake AI and a fake email sender."""

import json
from pathlib import Path

import httpx

from app.engine.executor import execute_run
from app.engine.nodes.actions import set_email_sender, set_http_transport
from app.engine.nodes.llm import set_llm_client
from app.models import RunStatus
from tests.test_executor import make_run

FILE = Path(__file__).parents[2] / "examples" / "job_digest.json"
WORKFLOW = json.loads(FILE.read_text())


async def test_the_email_is_plain_text_with_five_picks(db, fake_sleep):
    sent: list[str] = []
    picks = {f"pick_{n}": f"Good fit: Job {n} at Company\nSalary: not given" for n in range(1, 6)}

    async def fake_ai(prompt: str, max_tokens: int) -> dict:
        return {"text": json.dumps(picks), "tokens_used": 1, "cost_usd": 0.0}

    async def fake_send(to: str, subject: str, body: str) -> str:
        sent.append(body)
        return "email-1"

    set_http_transport(httpx.MockTransport(lambda request: httpx.Response(200, json={"jobs": []})))
    set_llm_client(fake_ai)
    set_email_sender(fake_send)
    try:
        run_id = await make_run(db, WORKFLOW["graph"])
        run = await execute_run(db, run_id, sleep=fake_sleep)
    finally:
        set_http_transport(None)
        set_llm_client(None)
        set_email_sender(None)

    assert run.status == RunStatus.SUCCEEDED
    assert sent[0].startswith("1. Good fit: Job 1 at Company\nSalary: not given\n\n2. Good fit: Job 2")
    assert "{" not in sent[0]
