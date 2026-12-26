"""Hybrid verification engine combining ML baseline, ChromaDB retrieval, NLI, and LLM."""

import logging
import time
from dataclasses import dataclass

from app.services.llm_explainer import ExplanationOutput, LLMExplainerService
from app.services.ml_classifier import MLClassificationResult, MLClassifierService
from app.services.nli_verifier import NLIResult, NLIVerifierService
from app.services.preprocessing import clean_claim_text
from app.services.vector_store import RetrievedPassage, VectorStoreService

logger = logging.getLogger(__name__)

# Conservative thresholds — semantic similarity alone NEVER means factual support.
MIN_SIMILARITY_THRESHOLD = 0.25
MIN_NLI_DECISION_CONFIDENCE = 0.55
CONFLICT_RATIO_THRESHOLD = 0.30


@dataclass
class VerificationOutput:
    """Complete structured output from the VeritasAI hybrid pipeline."""

    cleaned_claim: str
    verdict: str  # SUPPORTS | REFUTES | NOT_ENOUGH_INFO
    confidence: float
    has_conflict: bool
    low_evidence: bool
    ml_result: MLClassificationResult
    passages: list[RetrievedPassage]
    nli_results: list[NLIResult]
    support_count: int
    refute_count: int
    nei_count: int
    explanation: ExplanationOutput
    latency_ms: float


def aggregate_nli_verdict(
    passages: list[RetrievedPassage],
    nli_results: list[NLIResult],
) -> tuple[str, float, bool, bool, int, int, int]:
    """Combine per-passage NLI predictions while flagging conflict & weak evidence.

    Returns:
        (verdict, confidence, has_conflict, low_evidence, support_count, refute_count, nei_count)
    """
    if not passages or not nli_results:
        return ("NOT_ENOUGH_INFO", 0.0, False, True, 0, 0, 0)

    support_weight = 0.0
    refute_weight = 0.0
    nei_weight = 0.0
    support_count = 0
    refute_count = 0
    nei_count = 0

    for passage, nli in zip(passages, nli_results):
        # Weight each passage's vote by retrieval relevance * NLI confidence.
        weight = max(passage.similarity_score, 0.01) * nli.confidence
        if nli.label == "SUPPORTS" and nli.confidence >= MIN_NLI_DECISION_CONFIDENCE:
            support_weight += weight
            support_count += 1
        elif nli.label == "REFUTES" and nli.confidence >= MIN_NLI_DECISION_CONFIDENCE:
            refute_weight += weight
            refute_count += 1
        else:
            nei_weight += weight
            nei_count += 1

    stance_total = support_weight + refute_weight
    if stance_total == 0.0:
        # Either neutral evidence or low NLI confidence -> refuse to guess!
        avg_nei = round(sum(r.probabilities.get("NOT_ENOUGH_INFO", 0.0) for r in nli_results) / len(nli_results), 4)
        return ("NOT_ENOUGH_INFO", max(avg_nei, 0.35), False, True, 0, 0, nei_count)

    minority_ratio = min(support_weight, refute_weight) / stance_total
    has_conflict = support_count > 0 and refute_count > 0 and minority_ratio >= CONFLICT_RATIO_THRESHOLD

    total_weight = support_weight + refute_weight + nei_weight
    if has_conflict:
        # Conflicting credible evidence -> report honestly rather than faking certainty!
        return ("NOT_ENOUGH_INFO", round(max(support_weight, refute_weight) / total_weight, 4), True, False, support_count, refute_count, nei_count)

    if support_weight > refute_weight:
        confidence = support_weight / total_weight
        return ("SUPPORTS", round(confidence, 4), False, False, support_count, refute_count, nei_count)

    confidence = refute_weight / total_weight
    return ("REFUTES", round(confidence, 4), False, False, support_count, refute_count, nei_count)


class VerificationEngine:
    """Orchestrates ML classification, ChromaDB retrieval, NLI, and grounded explanation."""

    def __init__(
        self,
        ml_classifier: MLClassifierService,
        vector_store: VectorStoreService,
        nli_verifier: NLIVerifierService,
        explainer: LLMExplainerService,
        min_similarity: float = MIN_SIMILARITY_THRESHOLD,
    ) -> None:
        self.ml_classifier = ml_classifier
        self.vector_store = vector_store
        self.nli_verifier = nli_verifier
        self.explainer = explainer
        self.min_similarity = min_similarity

    def verify(
        self,
        claim_text: str,
        top_k: int = 5,
        dataset_filter: str | None = None,
        use_llm: bool = True,
    ) -> VerificationOutput:
        """Execute the full claim verification pipeline end to end."""
        t0 = time.perf_counter()
        cleaned = clean_claim_text(claim_text)

        # Branch 1: Classical ML text-pattern signal
        ml_result = self.ml_classifier.predict(cleaned)

        # Branch 2: Semantic evidence retrieval from ChromaDB
        passages = self.vector_store.search(
            query=cleaned,
            top_k=top_k,
            dataset_filter=dataset_filter,
            min_similarity=self.min_similarity,
        )

        # Step 3: NLI stance comparison on (evidence, claim) pairs
        nli_results = self.nli_verifier.predict_batch(
            premises=[p.text for p in passages],
            hypothesis=cleaned,
        )

        # Step 4: Transparent aggregation with conflict & low-evidence handling
        (
            verdict,
            confidence,
            has_conflict,
            low_evidence,
            support_count,
            refute_count,
            nei_count,
        ) = aggregate_nli_verdict(passages, nli_results)

        # Step 5: Grounded explanation (Groq when enabled & configured, safe fallback otherwise)
        if use_llm:
            explanation = self.explainer.explain(
                claim=cleaned,
                verdict=verdict,
                confidence=confidence,
                has_conflict=has_conflict,
                low_evidence=low_evidence,
                passages=passages,
                nli_results=nli_results,
            )
        else:
            explanation = ExplanationOutput(text="", provider="disabled", cited_ids=[])

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return VerificationOutput(
            cleaned_claim=cleaned,
            verdict=verdict,
            confidence=confidence,
            has_conflict=has_conflict,
            low_evidence=low_evidence,
            ml_result=ml_result,
            passages=passages,
            nli_results=nli_results,
            support_count=support_count,
            refute_count=refute_count,
            nei_count=nei_count,
            explanation=explanation,
            latency_ms=latency_ms,
        )
