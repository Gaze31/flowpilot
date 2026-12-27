"""The support workflow file, run from start to end with a fake website and a fake AI."""

import json
from pathlib import Path

import httpx

from app.engine.executor import execute_run
from app.engine.nodes.actions import set_http_transport
from app.engine.nodes.llm import set_llm_client
from app.engine.scheduler import schedule_of
from app.models import RunStatus
from app.schemas import WorkflowCreate
from tests.test_executor import make_run

FILE = Path(__file__).parents[2] / "examples" / "support_replies.json"
WORKFLOW = json.loads(FILE.read_text())


async def run_with(db, fake_sleep, monkeypatch, inbox: list, drafts: list):
    """Run the workflow. Returns the run, the prompt the AI saw and the drafts it posted."""
    monkeypatch.setenv("FLOWPILOT_SECRET_SUPPORT_KEY", "test-key")
    prompts: list[str] = []
    posted: list = []

    def website(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Support-Key"] == "test-key"
        if request.method == "GET":
            return httpx.Response(200, json=inbox)
        posted.append(json.loads(request.read()))
        return httpx.Response(200, json={"saved": len(drafts)})

    async def fake_ai(prompt: str, max_tokens: int) -> dict:
        prompts.append(prompt)
        return {"text": json.dumps({"drafts": drafts}), "tokens_used": 1, "cost_usd": 0.0}

    set_http_transport(httpx.MockTransport(website))
    set_llm_client(fake_ai)
    try:
        run_id = await make_run(db, WORKFLOW["graph"])
        run = await execute_run(db, run_id, sleep=fake_sleep)
    finally:
        set_http_transport(None)
        set_llm_client(None)
    return run, prompts[0], posted[0]


def test_it_is_private_and_runs_every_hour():
    assert WorkflowCreate(**WORKFLOW).private is True
    assert schedule_of(WORKFLOW["graph"]) == "7 * * * *"


async def test_message_goes_to_the_ai_and_the_draft_goes_back(db, fake_sleep, monkeypatch):
    inbox = [{"id": 5, "booking_id": None, "message": "Can I cancel?", "status": "new"}]
    drafts = [{"id": 5, "category": "cancellation", "draft_reply": "Hi! Yes, you can."}]

    run, prompt, posted = await run_with(db, fake_sleep, monkeypatch, inbox, drafts)

    assert run.status == RunStatus.SUCCEEDED
    assert "Can I cancel?" in prompt
    assert posted == {"drafts": drafts}


async def test_empty_inbox_is_not_an_error(db, fake_sleep, monkeypatch):
    run, _, posted = await run_with(db, fake_sleep, monkeypatch, [], [])

    assert run.status == RunStatus.SUCCEEDED
    assert posted == {"drafts": []}
