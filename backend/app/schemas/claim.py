"""Pydantic schemas for claim submission, verification requests, and history."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.evidence import EvidenceItem


class ClaimCreateRequest(BaseModel):
    """Payload to store a claim without running full verification yet."""

    claim_text: str = Field(..., min_length=5, max_length=2000)
    source_type: str = Field(default="text", max_length=32)


class ClaimVerifyRequest(BaseModel):
    """Payload to run end-to-end verification and persist the result."""

    claim_text: str = Field(..., min_length=5, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)
    dataset_filter: str | None = Field(default=None)
    use_llm: bool = Field(default=True)


class MLSignal(BaseModel):
    """Baseline text-only ML prediction details."""

    label: str
    confidence: float
    model_name: str


class VerificationDetail(BaseModel):
    """Complete structured verification result returned by the API."""

    id: str
    claim_id: str
    claim_text: str
    verdict: str
    confidence: float
    has_conflict: bool
    low_evidence: bool
    ml_signal: MLSignal
    support_count: int
    refute_count: int
    nei_count: int
    explanation: str
    explanation_provider: str
    latency_ms: float
    created_at: datetime
    evidence: list[EvidenceItem]


class ClaimSummary(BaseModel):
    """Lightweight claim row used for history tables."""

    id: str
    claim_text: str
    source_type: str
    created_at: datetime
    verdict: str | None = None
    confidence: float | None = None
    has_conflict: bool = False
    ml_label: str | None = None
    evidence_count: int = 0
