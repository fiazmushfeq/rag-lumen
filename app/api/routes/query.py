"""POST /query — retrieval-augmented generation endpoint.

1. Embed the question (query input_type for better retrieval).
2. ANN search pgvector for top-k chunks.
3. Send context + question to Claude; return grounded answer with sources.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.core.generator import generate_answer
from app.core.retriever import retrieve
from app.metrics import QUERY_TOTAL
from app.models.schemas import ChunkSource, QueryRequest, QueryResponse

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest) -> QueryResponse:
    chunks = await retrieve(req.question, req.top_k)
    answer = await generate_answer(req.question, chunks)

    QUERY_TOTAL.inc()

    sources = [
        ChunkSource(
            filename=c["filename"],
            chunk_index=c["chunk_index"],
            score=round(float(c["score"]), 4),
            excerpt=c["content"][:200],
        )
        for c in chunks
    ]

    return QueryResponse(answer=answer, sources=sources, question=req.question)
