"""Private workflows: visitors can't see them or their runs. The owner can."""

from app.core.config import get_settings

GRAPH = {"nodes": [{"id": "n1", "type": "trigger.manual", "config": {}}], "edges": []}
KEY = {"X-API-Key": "secret"}


async def test_visitors_cannot_see_a_private_workflow(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "api_key", "secret")
    body = {"name": "support", "graph": GRAPH, "private": True}
    workflow_id = (await client.post("/workflows", json=body, headers=KEY)).json()["id"]
    run_id = (await client.post(f"/workflows/{workflow_id}/runs", headers=KEY)).json()["id"]
    paths = [f"/workflows/{workflow_id}", f"/workflows/{workflow_id}/runs", f"/runs/{run_id}"]

    assert (await client.get("/workflows")).json() == []
    for path in paths:
        assert (await client.get(path)).status_code == 404
        assert (await client.get(path, headers=KEY)).status_code == 200


async def test_normal_workflows_stay_public(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "api_key", "secret")
    await client.post("/workflows", json={"name": "jobs", "graph": GRAPH}, headers=KEY)

    listed = (await client.get("/workflows")).json()

    assert [w["name"] for w in listed] == ["jobs"]
