"""Section-aware chunking: split on known clinical headings, not fixed sizes."""

import re

HEADINGS = {
    "diagnoses",
    "medications",
    "assessment",
    "discharge summary",
    "prescription",
    "laboratory report",
}
MAX_CHARS = 1200


def _split_long(text: str) -> list[str]:
    if len(text) <= MAX_CHARS:
        return [text]
    parts, buf = [], ""
    for line in text.split("\n"):
        if len(buf) + len(line) > MAX_CHARS and buf:
            parts.append(buf.strip())
            buf = ""
        buf += line + "\n"
    if buf.strip():
        parts.append(buf.strip())
    return parts


def chunk_page(text: str, page: int) -> list[dict]:
    sections: list[tuple[str, list[str]]] = [("header", [])]
    for line in text.split("\n"):
        key = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if key in HEADINGS:
            sections.append((key, []))
        else:
            sections[-1][1].append(line)
    chunks = []
    for name, lines in sections:
        body = "\n".join(lines).strip()
        if len(body) < 20:
            continue
        for part in _split_long(body):
            chunks.append({"section": name, "page": page, "text": part})
    return chunks
