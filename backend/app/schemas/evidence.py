"""Pydantic schemas for evidence passages and ChromaDB search."""

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    """One retrieved evidence passage annotated with NLI stance."""

    rank: int
    citation_id: str
    evidence_id: str
    dataset: str
    doc_id: str
    title: str
    passage_text: str
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    nli_label: str
    nli_confidence: float = Field(..., ge=0.0, le=1.0)
    source_type: str


class EvidenceSearchRequest(BaseModel):
    """Query payload for standalone semantic evidence search."""

    query: str = Field(..., min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    dataset_filter: str | None = Field(default=None)
    min_similarity: float = Field(default=0.0, ge=0.0, le=1.0)


class EvidenceSearchResult(BaseModel):
    """Evidence passage returned by standalone vector search."""

    evidence_id: str
    dataset: str
    doc_id: str
    title: str
    text: str
    similarity_score: float
    source_type: str


class EvidenceSearchResponse(BaseModel):
    """Collection metadata and ranked search results."""

    collection_count: int
    results: list[EvidenceSearchResult]
