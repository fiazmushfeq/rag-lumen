"""Recursive character text splitter.

Strategy
--------
1. _split  — recursively partition text on natural boundaries (\n\n → \n → ". " → " ")
             until every piece fits within *chunk_size* characters.
2. _merge  — greedily concatenate pieces into chunks ≤ chunk_size, seeding each new
             chunk with the last *overlap* characters of the previous one so retrieval
             has surrounding context.
"""

from __future__ import annotations

_SEPARATORS = ["\n\n", "\n", ". ", " "]


def chunk_text(text: str, chunk_size: int = 512, overlap: int = 50) -> list[str]:
    """Return a list of overlapping chunks derived from *text*."""
    text = text.strip()
    if not text:
        return []
    pieces = _split(text, _SEPARATORS, chunk_size)
    return _merge(pieces, chunk_size, overlap)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _split(text: str, separators: list[str], chunk_size: int) -> list[str]:
    """Recursively split *text* until every piece is ≤ chunk_size characters."""
    if len(text) <= chunk_size:
        return [text]

    for i, sep in enumerate(separators):
        if sep not in text:
            continue
        pieces = [p.strip() for p in text.split(sep) if p.strip()]
        next_seps = separators[i + 1 :]
        result: list[str] = []
        for piece in pieces:
            if len(piece) <= chunk_size:
                result.append(piece)
            else:
                result.extend(_split(piece, next_seps, chunk_size))
        return result

    # No separator matched — hard cut at chunk_size
    step = max(1, chunk_size)
    return [text[i : i + step] for i in range(0, len(text), step)]


def _merge(splits: list[str], chunk_size: int, overlap: int) -> list[str]:
    """Combine splits into chunks ≤ chunk_size, carrying *overlap* chars between chunks."""
    chunks: list[str] = []
    buf: list[str] = []
    buf_len = 0

    for split in splits:
        s_len = len(split)
        # +1 for the space separator we add between buf items
        join_overhead = 1 if buf else 0

        if buf and buf_len + join_overhead + s_len > chunk_size:
            chunk = " ".join(buf)
            chunks.append(chunk)
            # Seed the next chunk with the trailing *overlap* chars of the current one
            tail = chunk[-overlap:] if overlap else ""
            buf = [tail] if tail else []
            buf_len = len(tail)

        buf.append(split)
        buf_len += (1 if len(buf) > 1 else 0) + s_len

    if buf:
        chunks.append(" ".join(buf))

    return chunks
