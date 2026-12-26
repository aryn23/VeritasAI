"""SQLAlchemy ORM models for claims, verification results, and evidence matches."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Claim(Base):
    """Stores every submitted user claim with a unique UUID."""

    __tablename__ = "claims"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(String(32), default="text", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False, index=True
    )

    verification_result: Mapped["VerificationResult | None"] = relationship(
        back_populates="claim",
        uselist=False,
        cascade="all, delete-orphan",
    )


class VerificationResult(Base):
    """Stores the full hybrid verification output for a submitted claim."""

    __tablename__ = "verification_results"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    claim_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("claims.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # Final verdict & flags
    verdict: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    has_conflict: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    low_evidence: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Classical ML baseline signal (LIAR TF-IDF classifier)
    ml_label: Mapped[str] = mapped_column(String(32), nullable=False)
    ml_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    ml_model_name: Mapped[str] = mapped_column(String(64), nullable=False)

    # NLI vote counts
    support_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    refute_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    nei_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Grounded explanation & metadata
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    claim: Mapped[Claim] = relationship(back_populates="verification_result")
    evidence_matches: Mapped[list["EvidenceMatch"]] = relationship(
        back_populates="verification",
        cascade="all, delete-orphan",
        order_by="EvidenceMatch.rank",
    )


class EvidenceMatch(Base):
    """Stores each retrieved evidence passage and its NLI stance for a verification."""

    __tablename__ = "evidence_matches"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    verification_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("verification_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    citation_id: Mapped[str] = mapped_column(String(16), nullable=False)
    evidence_id: Mapped[str] = mapped_column(String(128), nullable=False)
    dataset: Mapped[str] = mapped_column(String(64), nullable=False)
    doc_id: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(320), nullable=False)
    passage_text: Mapped[str] = mapped_column(Text, nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    nli_label: Mapped[str] = mapped_column(String(32), nullable=False)
    nli_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)

    verification: Mapped[VerificationResult] = relationship(back_populates="evidence_matches")
