
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
        description="Question to ask about the uploaded documents",
    )

    top_k: int = Field(
        default=30,
        ge=1,
        le=100,
        description="Number of candidates to retrieve",
    )


class SourceReference(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    page_start: int | None = None
    page_end: int | None = None
    relevance_score: float


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceReference]
