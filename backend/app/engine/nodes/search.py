"""doc.search: finds the parts of a document that are closest to a question."""

from collections.abc import Awaitable, Callable
from typing import Any

from app.engine.nodes.base import Node, register
from app.engine.rag import find_closest, split_into_chunks
from app.errors import NonRetryableError

EmbedFn = Callable[[list[str]], Awaitable[list[list[float]]]]

_embed: EmbedFn | None = None


def set_embedder(embed: EmbedFn | None) -> None:
    global _embed
    _embed = embed


@register
class DocSearch(Node):
    type = "doc.search"

    async def run(self, config: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        if _embed is None:
            raise RuntimeError("no embedder configured: call set_embedder() first")

        question = config["question"]
        chunks = split_into_chunks(config["document"])
        if not chunks:
            raise NonRetryableError("the document is empty")

        vectors = await _embed([question, *chunks])
        closest = find_closest(vectors[0], chunks, vectors[1:], top=int(config.get("top", 3)))

        return {
            "text": "\n\n".join(chunk for _, chunk in closest),
            "matches": [{"score": round(score, 2), "text": chunk} for score, chunk in closest],
        }
