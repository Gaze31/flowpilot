"""Search inside a document, so an LLM step can answer from it."""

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
