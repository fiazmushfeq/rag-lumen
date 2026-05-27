"""Unit tests for the retrieval pipeline.

The DB and Voyage client are mocked so these run in CI with no external deps.
Focus: verify that retrieve() calls embed_query, passes the vector to the DB,
and returns well-shaped dicts.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.mark.asyncio
async def test_retrieve_embeds_and_queries_db():
    fake_embedding = [0.1] * 1024
    fake_row = {
        "id": "abc123",
        "filename": "test.pdf",
        "content": "some chunk text",
        "chunk_index": 0,
        "score": 0.92,
    }

    mock_conn = AsyncMock()
    mock_conn.fetch = AsyncMock(return_value=[fake_row])

    mock_pool = MagicMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("app.core.retriever.get_pool", AsyncMock(return_value=mock_pool)),
        patch("app.core.retriever.embed_query", AsyncMock(return_value=fake_embedding)),
    ):
        from app.core.retriever import retrieve

        results = await retrieve("what is the capital of France?", top_k=3)

    assert len(results) == 1
    assert results[0]["filename"] == "test.pdf"
    assert results[0]["score"] == 0.92
    mock_conn.fetch.assert_awaited_once()


@pytest.mark.asyncio
async def test_retrieve_passes_top_k_to_db():
    fake_embedding = [0.0] * 1024

    mock_conn = AsyncMock()
    mock_conn.fetch = AsyncMock(return_value=[])

    mock_pool = MagicMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("app.core.retriever.get_pool", AsyncMock(return_value=mock_pool)),
        patch("app.core.retriever.embed_query", AsyncMock(return_value=fake_embedding)),
    ):
        from app.core.retriever import retrieve

        await retrieve("test", top_k=7)

    call_args = mock_conn.fetch.call_args
    # Second positional arg after the SQL string and vector is top_k
    assert 7 in call_args.args, f"top_k=7 not found in DB call args: {call_args}"


@pytest.mark.asyncio
async def test_retrieve_returns_empty_list_on_no_results():
    mock_conn = AsyncMock()
    mock_conn.fetch = AsyncMock(return_value=[])

    mock_pool = MagicMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("app.core.retriever.get_pool", AsyncMock(return_value=mock_pool)),
        patch("app.core.retriever.embed_query", AsyncMock(return_value=[0.0] * 1024)),
    ):
        from app.core.retriever import retrieve

        results = await retrieve("obscure query with no matches")

    assert results == []
