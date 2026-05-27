"""Voyage AI embedding client.

Uses the async Voyage client so embedding calls never block the event loop.
Batching is handled by the caller (ingest route) to stay within API rate limits.
"""

from __future__ import annotations

import voyageai

from app.config import settings

_client: voyageai.AsyncClient | None = None


def _get_client() -> voyageai.AsyncClient:
    global _client
    if _client is None:
        _client = voyageai.AsyncClient(api_key=settings.voyage_api_key)
    return _client


async def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed a batch of document chunks (input_type="document")."""
    result = await _get_client().embed(
        texts,
        model=settings.embed_model,
        input_type="document",
    )
    return result.embeddings


async def embed_query(query: str) -> list[float]:
    """Embed a single query string (input_type="query")."""
    result = await _get_client().embed(
        [query],
        model=settings.embed_model,
        input_type="query",
    )
    return result.embeddings[0]
