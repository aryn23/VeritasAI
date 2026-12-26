"""Claim submission, verification, and history API routes."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.db.models import Claim, EvidenceMatch, VerificationResult
from app.db.session import get_db
from app.schemas.claim import (
    ClaimCreateRequest,
    ClaimSummary,
    ClaimVerifyRequest,
    MLSignal,
    VerificationDetail,
)
from app.schemas.evidence import EvidenceItem
from app.services.container import get_verification_engine
from app.services.preprocessing import clean_claim_text, normalize_for_lookup
from app.services.verification_engine import VerificationEngine

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/claims", tags=["Claims"])


def _to_detail(claim: Claim, result: VerificationResult) -> VerificationDetail:
    """Convert ORM Claim + VerificationResult rows into API response schema."""
    evidence_items = [
        EvidenceItem(
            rank=ev.rank,
            citation_id=ev.citation_id,
            evidence_id=ev.evidence_id,
            dataset=ev.dataset,
            doc_id=ev.doc_id,
            title=ev.title,
            passage_text=ev.passage_text,
            similarity_score=ev.similarity_score,
            nli_label=ev.nli_label,
            nli_confidence=ev.nli_confidence,
            source_type=ev.source_type,
        )
        for ev in result.evidence_matches
    ]
    return VerificationDetail(
        id=result.id,
        claim_id=claim.id,
        claim_text=claim.claim_text,
        verdict=result.verdict,
        confidence=result.confidence,
        has_conflict=result.has_conflict,
        low_evidence=result.low_evidence,
        ml_signal=MLSignal(
            label=result.ml_label,
            confidence=result.ml_confidence,
            model_name=result.ml_model_name,
        ),
        support_count=result.support_count,
        refute_count=result.refute_count,
        nei_count=result.nei_count,
        explanation=result.explanation,
        explanation_provider=result.explanation_provider,
        latency_ms=result.latency_ms,
        created_at=result.created_at,
        evidence=evidence_items,
    )


@router.post("", response_model=ClaimSummary, status_code=status.HTTP_201_CREATED)
def create_claim(payload: ClaimCreateRequest, db: Session = Depends(get_db)) -> ClaimSummary:
    """Store a submitted claim in the relational database with a unique ID."""
    cleaned = clean_claim_text(payload.claim_text)
    if len(cleaned) < 5:
        raise HTTPException(status_code=422, detail="Claim must contain at least 5 non-space characters.")

    claim = Claim(
        claim_text=cleaned,
        normalized_text=normalize_for_lookup(cleaned),
        source_type=payload.source_type,
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)

    return ClaimSummary(
        id=claim.id,
        claim_text=claim.claim_text,
        source_type=claim.source_type,
        created_at=claim.created_at,
    )


@router.post("/verify", response_model=VerificationDetail)
def verify_claim(
    payload: ClaimVerifyRequest,
    db: Session = Depends(get_db),
    engine: VerificationEngine = Depends(get_verification_engine),
) -> VerificationDetail:
    """Run hybrid ML + ChromaDB + NLI + LLM verification and persist the result."""
    cleaned = clean_claim_text(payload.claim_text)
    if len(cleaned) < 5:
        raise HTTPException(status_code=422, detail="Claim must contain at least 5 non-space characters.")

    output = engine.verify(
        claim_text=cleaned,
        top_k=payload.top_k,
        dataset_filter=payload.dataset_filter,
        use_llm=payload.use_llm,
    )

    claim = Claim(
        claim_text=output.cleaned_claim,
        normalized_text=normalize_for_lookup(output.cleaned_claim),
        source_type="text",
    )
    db.add(claim)
    db.flush()

    result = VerificationResult(
        claim_id=claim.id,
        verdict=output.verdict,
        confidence=output.confidence,
        has_conflict=output.has_conflict,
        low_evidence=output.low_evidence,
        ml_label=output.ml_result.label,
        ml_confidence=output.ml_result.confidence,
        ml_model_name=output.ml_result.model_name,
        support_count=output.support_count,
        refute_count=output.refute_count,
        nei_count=output.nei_count,
        explanation=output.explanation.text,
        explanation_provider=output.explanation.provider,
        latency_ms=output.latency_ms,
    )
    db.add(result)
    db.flush()

    for idx, (passage, nli) in enumerate(zip(output.passages, output.nli_results), start=1):
        match = EvidenceMatch(
            verification_id=result.id,
            rank=idx,
            citation_id=f"E{idx}",
            evidence_id=passage.evidence_id,
            dataset=passage.dataset,
            doc_id=passage.doc_id,
            title=passage.title,
            passage_text=passage.text,
            similarity_score=passage.similarity_score,
            nli_label=nli.label,
            nli_confidence=nli.confidence,
            source_type=passage.source_type,
        )
        db.add(match)

    db.commit()
    db.refresh(result)
    db.refresh(claim)

    logger.info("Verified claim %s -> %s (%.2f ms)", claim.id, result.verdict, result.latency_ms)
    return _to_detail(claim, result)


@router.get("", response_model=list[ClaimSummary])
def list_claims(
    limit: int = Query(default=50, ge=1, le=200),
    verdict: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ClaimSummary]:
    """List submitted claims with optional verdict & text search filters."""
    query = (
        db.query(Claim)
        .options(
            joinedload(Claim.verification_result).joinedload(VerificationResult.evidence_matches)
        )
        .order_by(desc(Claim.created_at))
    )
    if search and search.strip():
        pattern = f"%{search.strip().lower()}%"
        query = query.filter(Claim.normalized_text.like(pattern))

    claims = query.limit(limit).all()
    summaries: list[ClaimSummary] = []
    for claim in claims:
        vr = claim.verification_result
        if verdict and (vr is None or vr.verdict.upper() != verdict.upper()):
            continue
        summaries.append(
            ClaimSummary(
                id=claim.id,
                claim_text=claim.claim_text,
                source_type=claim.source_type,
                created_at=claim.created_at,
                verdict=vr.verdict if vr else None,
                confidence=vr.confidence if vr else None,
                has_conflict=vr.has_conflict if vr else False,
                ml_label=vr.ml_label if vr else None,
                evidence_count=len(vr.evidence_matches) if vr else 0,
            )
        )
    return summaries


@router.get("/{claim_id}", response_model=VerificationDetail)
def get_claim_detail(claim_id: str, db: Session = Depends(get_db)) -> VerificationDetail:
    """Fetch a single verified claim with all evidence matches."""
    claim = (
        db.query(Claim)
        .options(
            joinedload(Claim.verification_result).joinedload(VerificationResult.evidence_matches)
        )
        .filter(Claim.id == claim_id)
        .first()
    )
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.verification_result is None:
        raise HTTPException(status_code=404, detail="Claim has not been verified yet")
    return _to_detail(claim, claim.verification_result)
