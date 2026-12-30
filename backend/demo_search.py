"""Try doc.search with the real Gemini. Run: python demo_search.py"""

import asyncio

import httpx

from app.engine.nodes.search import DocSearch
from app.engine.providers import plug_in_providers

POLICY_URL = "https://raw.githubusercontent.com/Gaze31/event-ticket-booking/main/backend/data/policies.md"
QUESTIONS = [
    "Can I bring a backpack?",
    "I need 15 seats for my office",
    "My friend can't come, can I drop one ticket?",
    "Do you sell food inside?",
]


async def main() -> None:
    plug_in_providers()
    document = httpx.get(POLICY_URL).raise_for_status().text

    for question in QUESTIONS:
        out = await DocSearch().run({"document": document, "question": question, "top": 2}, {})
        print("\nQ:", question)
        for match in out["matches"]:
            print(match["score"], match["text"][:90])


if __name__ == "__main__":
    asyncio.run(main())
