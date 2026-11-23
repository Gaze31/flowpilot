"""Secrets: filled in only while a step runs, never saved anywhere."""

from typing import Any

from app.engine.executor import execute_run
from app.engine.nodes.base import Node, register
from app.models import RunStatus
from tests.conftest import chain_graph
from tests.test_executor import make_run, steps_of

SECRET = "sk-test-1234567890"


@register
class LeakyFailNode(Node):
    """Fails with an error that contains its URL, like the HTTP step does."""

    type = "test.leaky_fail"
    retryable = False

    async def run(self, config: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError(f"request rejected from {config['url']}")


async def test_secret_is_used_but_never_saved(db, fake_sleep, monkeypatch):
    monkeypatch.setenv("FLOWPILOT_SECRET_DEMO_KEY", SECRET)
    run_id = await make_run(db, chain_graph(("n1", "test.echo", {"url": "https://api.example.com?key={{secrets.DEMO_KEY}}"})))
    run = await execute_run(db, run_id, sleep=fake_sleep)
    assert run.status == RunStatus.SUCCEEDED
    step = (await steps_of(db, run_id))[0]
    assert step.input == {"url": "https://api.example.com?key=***"}
    assert step.output == {"url": "https://api.example.com?key=***"}


async def test_secret_is_removed_from_error_messages(db, fake_sleep, monkeypatch):
    monkeypatch.setenv("FLOWPILOT_SECRET_DEMO_KEY", SECRET)
    run_id = await make_run(
        db, chain_graph(("n1", "test.leaky_fail", {"url": "https://api.example.com?key={{secrets.DEMO_KEY}}"}))
    )
    run = await execute_run(db, run_id, sleep=fake_sleep)
    assert run.status == RunStatus.FAILED
    step = (await steps_of(db, run_id))[0]
    assert SECRET not in step.error and "***" in step.error
    assert SECRET not in run.error


async def test_only_prefixed_variables_are_secrets(db, fake_sleep, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", SECRET)
    run_id = await make_run(db, chain_graph(("n1", "test.echo", {"key": "{{secrets.LLM_API_KEY}}"})))
    run = await execute_run(db, run_id, sleep=fake_sleep)
    assert run.status == RunStatus.FAILED
    assert SECRET not in (run.error or "")
