"""Vector similarity retrieval from pgvector.

Uses cosine distance (<=>). The SELECT computes similarity as 1 − distance
so callers receive a score in [0, 1] where 1 is identical.
"""

from __future__ import annotations

from app.core.embedder import embed_query
from app.db.client import get_pool


async def retrieve(question: str, top_k: int = 5) -> list[dict]:
    """Return the *top_k* most relevant chunks for *question*."""
    pool = await get_pool()
    query_embedding = await embed_query(question)

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                id::text,
                filename,
                content,
                chunk_index,
                1 - (embedding <=> $1::vector) AS score
            FROM documents
            ORDER BY embedding <=> $1::vector
            LIMIT $2
            """,
            query_embedding,
            top_k,
        )

    return [dict(row) for row in rows]
