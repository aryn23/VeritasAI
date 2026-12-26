"""Comprehensive tests for verification engine, conflict handling, explainer, and API routes."""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.services.container import get_verification_engine
from app.services.llm_explainer import (
    ExplanationOutput,
    LLMExplainerService,
    _extract_valid_citations,
)
from app.services.ml_classifier import MLClassificationResult
from app.services.nli_verifier import NLIResult
from app.services.vector_store import RetrievedPassage
from app.services.verification_engine import (
    VerificationOutput,
    aggregate_nli_verdict,
)


def _sample_passage(idx: int, sim: float = 0.72) -> RetrievedPassage:
    return RetrievedPassage(
        evidence_id=f"scifact:{idx}",
        text=f"Sample evidence text {idx}.",
        similarity_score=sim,
        dataset="scifact",
        doc_id=str(idx),
        title=f"Paper {idx}",
        source_type="s2orc_scifact_abstract",
        metadata={"dataset": "scifact", "doc_id": str(idx)},
    )


def _sample_nli(label: str, conf: float) -> NLIResult:
    return NLIResult(
        label=label,
        confidence=conf,
        probabilities={
            "SUPPORTS": conf if label == "SUPPORTS" else 0.1,
            "REFUTES": conf if label == "REFUTES" else 0.1,
            "NOT_ENOUGH_INFO": conf if label == "NOT_ENOUGH_INFO" else 0.1,
        },
    )


def test_aggregate_nli_supports() -> None:
    passages = [_sample_passage(1), _sample_passage(2)]
    nli = [_sample_nli("SUPPORTS", 0.90), _sample_nli("SUPPORTS", 0.85)]
    verdict, conf, conflict, low_ev, sup, ref, nei = aggregate_nli_verdict(passages, nli)
    assert verdict == "SUPPORTS"
    assert conf > 0.8
    assert conflict is False
    assert low_ev is False
    assert (sup, ref, nei) == (2, 0, 0)


def test_aggregate_nli_refutes() -> None:
    passages = [_sample_passage(1)]
    nli = [_sample_nli("REFUTES", 0.92)]
    verdict, _, conflict, low_ev, sup, ref, _ = aggregate_nli_verdict(passages, nli)
    assert verdict == "REFUTES"
    assert conflict is False
    assert low_ev is False
    assert (sup, ref) == (0, 1)


def test_aggregate_nli_flags_conflict() -> None:
    passages = [_sample_passage(1, 0.8), _sample_passage(2, 0.78)]
    nli = [_sample_nli("SUPPORTS", 0.85), _sample_nli("REFUTES", 0.84)]
    verdict, _, conflict, low_ev, sup, ref, _ = aggregate_nli_verdict(passages, nli)
    assert verdict == "NOT_ENOUGH_INFO"
    assert conflict is True
    assert low_ev is False
    assert (sup, ref) == (1, 1)


def test_aggregate_nli_empty_returns_low_evidence() -> None:
    verdict, conf, conflict, low_ev, *_ = aggregate_nli_verdict([], [])
    assert verdict == "NOT_ENOUGH_INFO"
    assert conf == 0.0
    assert conflict is False
    assert low_ev is True


def test_explainer_fallback_and_citation_validation() -> None:
    assert _extract_valid_citations("See [E1], [E2], and bogus [E99]!", max_count=2) == [
        "E1",
        "E2",
    ]
    explainer = LLMExplainerService(provider=None)
    out = explainer.explain(
        claim="Test claim",
        verdict="NOT_ENOUGH_INFO",
        confidence=0.0,
        has_conflict=False,
        low_evidence=True,
        passages=[],
        nli_results=[],
    )
    assert out.provider == "deterministic_fallback"
    assert "NOT_ENOUGH_INFO" in out.text


class _FakeEngine:
    def verify(self, claim_text: str, top_k: int = 5, dataset_filter=None, use_llm: bool = True):
        passage = _sample_passage(42, 0.81)
        nli = _sample_nli("SUPPORTS", 0.88)
        return VerificationOutput(
            cleaned_claim=claim_text,
            verdict="SUPPORTS",
            confidence=0.88,
            has_conflict=False,
            low_evidence=False,
            ml_result=MLClassificationResult(
                label="reliable",
                confidence=0.64,
                model_name="logistic_regression",
                probabilities={"unreliable": 0.36, "reliable": 0.64},
            ),
            passages=[passage],
            nli_results=[nli],
            support_count=1,
            refute_count=0,
            nei_count=0,
            explanation=ExplanationOutput(
                text="Evidence [E1] supports the claim.",
                provider="test_stub",
                cited_ids=["E1"],
            ),
            latency_ms=42.5,
        )


def test_claims_verify_history_and_analytics_api() -> None:
    """Exercise POST /claims/verify, GET /claims, GET /claims/{id}, GET /analytics/summary."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_verification_engine] = lambda: _FakeEngine()

    try:
        client = TestClient(app)
        resp = client.post(
            "/api/v1/claims/verify",
            json={"claim_text": "Aspirin improves colorectal cancer survival.", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["verdict"] == "SUPPORTS"
        assert body["evidence"][0]["citation_id"] == "E1"
        claim_id = body["claim_id"]

        # History endpoint
        hist = client.get("/api/v1/claims?verdict=SUPPORTS")
        assert hist.status_code == 200
        assert len(hist.json()) == 1
        assert hist.json()[0]["id"] == claim_id

        # Detail endpoint
        detail = client.get(f"/api/v1/claims/{claim_id}")
        assert detail.status_code == 200
        assert detail.json()["explanation_provider"] == "test_stub"

        # Validation error on short claim
        bad = client.post("/api/v1/claims/verify", json={"claim_text": "Hi"})
        assert bad.status_code == 422

        # Analytics summary
        analytics = client.get("/api/v1/analytics/summary")
        assert analytics.status_code == 200
        stats = analytics.json()["database_stats"]
        assert stats["total_claims"] == 1
        assert stats["total_verified"] == 1
    finally:
        app.dependency_overrides.clear()
