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

        questions = config["question"]
        if not isinstance(questions, list):
            questions = [questions]
        if "text_key" in config:
            questions = [item[config["text_key"]] for item in questions]
        if not questions:
            return {"text": "", "matches": []}

        chunks = split_into_chunks(config["document"])
        if not chunks:
            raise NonRetryableError("the document is empty")

        vectors = await _embed([*questions, *chunks])
        question_vectors = vectors[: len(questions)]
        chunk_vectors = vectors[len(questions) :]

        best: dict[str, float] = {}
        for vector in question_vectors:
            for score, chunk in find_closest(vector, chunks, chunk_vectors, top=int(config.get("top", 3))):
                best[chunk] = max(score, best.get(chunk, score))

        return {
            "text": "\n\n".join(best),
            "matches": [{"score": round(score, 2), "text": chunk} for chunk, score in best.items()],
        }
