from pydantic import BaseModel


class IngestResponse(BaseModel):
    document_id: str
    chunks_stored: int
    filename: str


class QueryRequest(BaseModel):
    question: str
    top_k: int = 5


class ChunkSource(BaseModel):
    filename: str
    chunk_index: int
    score: float
    excerpt: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[ChunkSource]
    question: str


class HealthResponse(BaseModel):
    status: str
