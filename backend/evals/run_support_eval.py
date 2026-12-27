"""Eval for the support replies prompt: customer messages, checked by simple rules.

Run from backend/ (uses the real Gemini key from backend/.env):
    python -m evals.run_support_eval                  (20 practice messages)
    python -m evals.run_support_eval support_holdout  (10 messages never used to fix the prompt)

The rules catch clear mistakes only. A person still has to read the replies.
"""

import asyncio
import json
import sys
from pathlib import Path

from app.core.config import get_settings
from app.engine.nodes.llm import LLMPrompt
from app.engine.providers import plug_in_providers
from app.engine.templating import render

EVALS_DIR = Path(__file__).resolve().parent
WORKFLOW = EVALS_DIR.parent.parent / "examples" / "support_replies.json"
BATCH_SIZE = 5  # the real inbox also sends 5 at a time

FALSE_PROMISES = [
    "i have cancelled",
    "i've cancelled",
    "we have cancelled",
    "we've cancelled",
    "has been cancelled",
    "has been refunded",
    "is refunded",
    "we have refunded",
    "you will get a refund",
    "you will get your money back",
]


def find_problems(item: dict, draft: dict | None) -> list[str]:
    """What is wrong with one draft. An empty list means it passed every rule."""
    if draft is None:
        return ["no reply"]
    reply = str(draft.get("draft_reply", ""))
    text = reply.lower().replace("’", "'")

    problems = []
    if draft.get("category") != item["category"]:
        problems.append(f"category is {draft.get('category')}, expected {item['category']}")
    if not text.startswith("hi"):
        problems.append("does not start with Hi")
    if item["needs_team"] and "team" not in text:
        problems.append("should say that the team will check")
    for phrase in FALSE_PROMISES:
        if phrase in text:
            problems.append(f"false promise: {phrase}")
    return problems


async def ask(config: dict, batch: list[dict]) -> tuple[dict[int, dict], int]:
    """Send one batch to the real AI step. Returns the drafts by message id, and the tokens used."""
    inbox = [{"id": m["id"], "booking_id": None, "message": m["message"], "status": "new"} for m in batch]
    filled = render(config, {"n2": {"output": {"body": inbox}}})
    out = await LLMPrompt().run(filled, {})
    return {draft["id"]: draft for draft in out["json"]["drafts"]}, out["tokens_used"]


async def main(name: str) -> int:
    if not get_settings().llm_api_key:
        print("LLM_API_KEY is not set in backend/.env", file=sys.stderr)
        return 1
    plug_in_providers()

    messages = json.loads((EVALS_DIR / f"{name}.json").read_text())
    workflow = json.loads(WORKFLOW.read_text())
    config = next(n["config"] for n in workflow["graph"]["nodes"] if n["type"] == "llm.prompt")

    passed = 0
    tokens = 0
    for start in range(0, len(messages), BATCH_SIZE):
        batch = messages[start : start + BATCH_SIZE]
        drafts, used = await ask(config, batch)
        tokens += used
        for item in batch:
            draft = drafts.get(item["id"])
            problems = find_problems(item, draft)
            passed += not problems
            print(f"\n{'PASS' if not problems else 'FAIL'} #{item['id']} {item['message']}")
            print(f"     {draft['draft_reply'] if draft else '-'}")
            for problem in problems:
                print(f"     -> {problem}")

    print(f"\n{passed} of {len(messages)} passed, {tokens} tokens")
    return 0


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "support_messages"
    sys.exit(asyncio.run(main(name)))
