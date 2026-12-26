"""Standalone ChromaDB semantic evidence search routes."""

from fastapi import APIRouter, Depends

from app.schemas.evidence import (
    EvidenceSearchRequest,
    EvidenceSearchResponse,
    EvidenceSearchResult,
)
from app.services.container import get_vector_store
from app.services.vector_store import VectorStoreService

router = APIRouter(prefix="/evidence", tags=["Evidence"])


@router.post("/search", response_model=EvidenceSearchResponse)
def search_evidence(
    payload: EvidenceSearchRequest,
    vector_store: VectorStoreService = Depends(get_vector_store),
) -> EvidenceSearchResponse:
    """Query persistent ChromaDB directly to inspect semantic evidence retrieval."""
    passages = vector_store.search(
        query=payload.query,
        top_k=payload.top_k,
        dataset_filter=payload.dataset_filter,
        min_similarity=payload.min_similarity,
    )
    return EvidenceSearchResponse(
        collection_count=vector_store.document_count(),
        results=[
            EvidenceSearchResult(
                evidence_id=p.evidence_id,
                dataset=p.dataset,
                doc_id=p.doc_id,
                title=p.title,
                text=p.text,
                similarity_score=p.similarity_score,
                source_type=p.source_type,
            )
            for p in passages
        ],
    )
