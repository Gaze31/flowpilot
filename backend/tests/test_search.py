"""The doc.search step, tested with a FAKE embedder only (never the real API)."""

import pytest

from app.engine.nodes.search import DocSearch, set_embedder
from app.errors import NonRetryableError

DOCUMENT = "# Prices\n\nA ticket costs 100.\n# Entry\n\nBring a photo ID."


async def fake_embed(texts: list[str]) -> list[list[float]]:
    return [[1, 0] if "cost" in text else [0, 1] for text in texts]


@pytest.fixture(autouse=True)
def plug_in_fake():
    set_embedder(fake_embed)
    yield
    set_embedder(None)


async def test_returns_the_piece_that_answers_the_question():
    out = await DocSearch().run({"document": DOCUMENT, "question": "How much does it cost?", "top": 1}, {})

    assert out["text"] == "Prices: A ticket costs 100."
    assert out["matches"] == [{"score": 1.0, "text": "Prices: A ticket costs 100."}]


async def test_empty_document_fails_without_retrying():
    with pytest.raises(NonRetryableError):
        await DocSearch().run({"document": "", "question": "How much does it cost?"}, {})


async def test_fails_clearly_when_no_embedder_is_plugged_in():
    set_embedder(None)

    with pytest.raises(RuntimeError, match="no embedder"):
        await DocSearch().run({"document": DOCUMENT, "question": "How much?"}, {})


async def test_searches_for_every_message_in_a_list():
    messages = [{"id": 1, "message": "What does it cost?"}, {"id": 2, "message": "Which papers do I bring?"}]

    out = await DocSearch().run({"document": DOCUMENT, "question": messages, "text_key": "message", "top": 1}, {})

    assert out["text"] == "Prices: A ticket costs 100.\n\nEntry: Bring a photo ID."


async def test_no_messages_means_nothing_to_search():
    out = await DocSearch().run({"document": DOCUMENT, "question": [], "text_key": "message"}, {})

    assert out == {"text": "", "matches": []}
