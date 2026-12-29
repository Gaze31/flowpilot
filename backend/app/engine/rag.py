"""Search inside a document, so an LLM step can answer from it."""

import math
import re


def split_into_chunks(text: str, max_chars: int = 600) -> list[str]:
    text = re.sub(r"^(#+ .*)$", r"\n\n\1\n\n", text, flags=re.MULTILINE)
    chunks = []
    label = ""

    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith("#"):
            label = block.lstrip("#").strip() + ": "
            continue

        room = max_chars - len(label)
        while len(block) > room:
            cut = block.rfind(" ", 0, room)
            if cut <= 0:
                cut = room
            chunks.append(label + block[:cut].strip())
            block = block[cut:].strip()
        chunks.append(label + block)

    return chunks


def similarity(a: list[float], b: list[float]) -> float:
    """1.0 means the same meaning. Close to 0 means not related."""
    total = 0.0
    for x, y in zip(a, b, strict=True):
        total += x * y
    return total / (math.hypot(*a) * math.hypot(*b))


def find_closest(question: list[float], chunks: list[str], vectors: list[list[float]], top: int = 3) -> list[tuple[float, str]]:
    scored = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        scored.append((similarity(question, vector), chunk))
    scored.sort(reverse=True)
    return scored[:top]
