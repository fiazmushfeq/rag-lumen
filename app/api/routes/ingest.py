"""POST /ingest — document ingestion pipeline.

Accepts a multipart file upload (PDF or plain text), chunks the content,
embeds every chunk via Voyage AI, and bulk-inserts into pgvector.
All I/O is async; PDF extraction is the only CPU-bound step and runs
quickly enough on the default uvicorn worker pool for a portfolio workload.
"""

from __future__ import annotations

import fitz  # PyMuPDF
from fastapi import APIRouter, HTTPException, UploadFile

from app.config import settings
from app.core.chunker import chunk_text
from app.core.embedder import embed_documents
from app.db.client import get_pool
from app.metrics import INGEST_CHUNKS_TOTAL
from app.models.schemas import IngestResponse

router = APIRouter()

_VOYAGE_BATCH = 128  # max texts per Voyage embed call


@router.post("/ingest", response_model=IngestResponse)
async def ingest(file: UploadFile) -> IngestResponse:
    raw = await file.read()
    filename = file.filename or "unknown"

    text = _extract_text(raw, filename)
    if not text.strip():
        raise HTTPException(status_code=422, detail="No extractable text found in document.")

    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise HTTPException(status_code=422, detail="Document produced no chunks after splitting.")

    # Embed in batches to respect Voyage rate limits
    embeddings: list[list[float]] = []
    for i in range(0, len(chunks), _VOYAGE_BATCH):
        batch = chunks[i : i + _VOYAGE_BATCH]
        embeddings.extend(await embed_documents(batch))

    pool = await get_pool()
    first_id: str = ""

    async with pool.acquire() as conn:
        async with conn.transaction():
            for idx, (chunk, emb) in enumerate(zip(chunks, embeddings)):
                row = await conn.fetchrow(
                    """
                    INSERT INTO documents (filename, content, chunk_index, embedding)
                    VALUES ($1, $2, $3, $4)
                    RETURNING id::text
                    """,
                    filename,
                    chunk,
                    idx,
                    emb,
                )
                if idx == 0:
                    first_id = row["id"]

    INGEST_CHUNKS_TOTAL.inc(len(chunks))

    return IngestResponse(
        document_id=first_id,
        chunks_stored=len(chunks),
        filename=filename,
    )


def _extract_text(content: bytes, filename: str) -> str:
    if filename.lower().endswith(".pdf"):
        doc = fitz.open(stream=content, filetype="pdf")
        return "\n\n".join(page.get_text() for page in doc)
    return content.decode("utf-8", errors="replace")
