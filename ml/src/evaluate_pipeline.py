"""Phase 9: Controlled 4-system ablation study on held-out SciFact dev split."""

import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

# Ensure backend/app is importable so we evaluate the exact production services.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.services.embeddings import EmbeddingService  # noqa: E402
from app.services.llm_explainer import LLMExplainerService  # noqa: E402
from app.services.ml_classifier import MLClassifierService  # noqa: E402
from app.services.nli_verifier import NLIVerifierService  # noqa: E402
from app.services.vector_store import VectorStoreService  # noqa: E402
from app.services.verification_engine import (  # noqa: E402
    MIN_SIMILARITY_THRESHOLD,
    VerificationEngine,
)
from ml.src.config import SCIFACT_DIR  # noqa: E402
from ml.src.label_mapping import derive_scifact_label  # noqa: E402

logger = logging.getLogger(__name__)
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"


def load_scifact_dev(limit: int | None = None) -> list[dict[str, Any]]:
    """Load labeled SciFact dev claims (held-out from training)."""
    dev_path = SCIFACT_DIR / "data" / "claims_dev.jsonl"
    rows: list[dict[str, Any]] = []
    with dev_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            item = json.loads(line)
            label = derive_scifact_label(item.get("evidence", {}))
            rows.append(
                {
                    "id": str(item["id"]),
                    "claim": str(item["claim"]),
                    "gold_label": label,
                    "gold_doc_ids": {str(d) for d in item.get("cited_doc_ids", [])},
                }
            )
    return rows[:limit] if limit else rows


def _compute_3way_metrics(y_true: list[str], y_pred: list[str]) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
    }


def run_ablation(top_k: int = 5, limit: int | None = None) -> dict[str, Any]:
    """Run controlled comparison across 4 VeritasAI system configurations."""
    settings = get_settings()
    claims = load_scifact_dev(limit=limit)
    logger.info("Running ablation on %d held-out SciFact dev claims (top_k=%d)", len(claims), top_k)

    ml_service = MLClassifierService()
    ml_service.load()
    embeddings = EmbeddingService()
    embeddings.load()
    vector_store = VectorStoreService(
        persist_dir=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection_name,
        embedding_service=embeddings,
    )
    vector_store.connect()
    nli = NLIVerifierService()
    nli.load()
    explainer = LLMExplainerService.from_settings(
        llm_provider=settings.llm_provider,
        groq_api_key=settings.groq_api_key,
        groq_model=settings.groq_model,
    )
    engine = VerificationEngine(
        ml_classifier=ml_service,
        vector_store=vector_store,
        nli_verifier=nli,
        explainer=explainer,
        min_similarity=MIN_SIMILARITY_THRESHOLD,
    )

    gold_labels = [c["gold_label"] for c in claims]

    # 1. ML-only (LIAR TF-IDF classifier — cannot predict NOT_ENOUGH_INFO!)
    t0 = time.perf_counter()
    ml_preds: list[str] = []
    for item in claims:
        pred = ml_service.predict(item["claim"])
        ml_preds.append("SUPPORTS" if pred.label == "reliable" else "REFUTES")
    ml_latency = ((time.perf_counter() - t0) / len(claims)) * 1000.0
    ml_only_metrics = _compute_3way_metrics(gold_labels, ml_preds)

    # 2. ML + Semantic Retrieval (ChromaDB Recall@K + mean top-1 similarity)
    t0 = time.perf_counter()
    recall_hits = 0
    verifiable_count = 0
    top1_sims: list[float] = []
    retrieval_only_preds: list[str] = []
    for item in claims:
        passages = vector_store.search(item["claim"], top_k=top_k, min_similarity=0.0)
        retrieved_docs = {p.doc_id for p in passages}
        if item["gold_doc_ids"]:
            verifiable_count += 1
            if retrieved_docs & item["gold_doc_ids"]:
                recall_hits += 1
        top1_sim = passages[0].similarity_score if passages else 0.0
        top1_sims.append(top1_sim)
        # Naive similarity-only baseline shows why similarity != factual verification!
        retrieval_only_preds.append("SUPPORTS" if top1_sim >= 0.45 else "NOT_ENOUGH_INFO")
    ret_latency = ((time.perf_counter() - t0) / len(claims)) * 1000.0
    recall_at_k = recall_hits / max(verifiable_count, 1)
    retrieval_metrics = _compute_3way_metrics(gold_labels, retrieval_only_preds)

    # 3. ML + Retrieval + NLI
    t0 = time.perf_counter()
    nli_preds: list[str] = []
    conflict_flags = 0
    low_evidence_flags = 0
    for item in claims:
        out = engine.verify(item["claim"], top_k=top_k, use_llm=False)
        nli_preds.append(out.verdict)
        if out.has_conflict:
            conflict_flags += 1
        if out.low_evidence:
            low_evidence_flags += 1
    nli_latency = ((time.perf_counter() - t0) / len(claims)) * 1000.0
    nli_metrics = _compute_3way_metrics(gold_labels, nli_preds)

    # 4. Full Hybrid (ML + Retrieval + NLI + Explainer)
    # Run explanation grounding check on a clean 20-claim slice to respect API rate limits if Groq is active.
    hybrid_slice = claims[:20]
    t0 = time.perf_counter()
    cited_count = 0
    providers_used: set[str] = set()
    for item in hybrid_slice:
        out = engine.verify(item["claim"], top_k=top_k, use_llm=True)
        providers_used.add(out.explanation.provider)
        if out.explanation.cited_ids or out.low_evidence:
            cited_count += 1
    hybrid_latency = ((time.perf_counter() - t0) / len(hybrid_slice)) * 1000.0

    report = {
        "evaluation_dataset": "SciFact dev (held-out)",
        "num_claims": len(claims),
        "verifiable_claims_with_gold_docs": verifiable_count,
        "top_k": top_k,
        "nli_model": nli.model_name,
        "embedding_model": embeddings.model_name,
        "systems": [
            {
                "id": "ml_only",
                "name": "1. ML-Only (LIAR TF-IDF)",
                **ml_only_metrics,
                "recall_at_k": None,
                "avg_latency_ms": round(ml_latency, 2),
                "note": "Cross-domain baseline trained on political claims; cannot output NOT_ENOUGH_INFO.",
            },
            {
                "id": "ml_retrieval",
                "name": "2. ML + ChromaDB Retrieval",
                **retrieval_metrics,
                "recall_at_k": round(recall_at_k, 4),
                "mean_top1_similarity": round(sum(top1_sims) / max(len(top1_sims), 1), 4),
                "avg_latency_ms": round(ret_latency, 2),
                "note": "Similarity threshold alone cannot detect contradictions (REFUTES).",
            },
            {
                "id": "ml_retrieval_nli",
                "name": "3. ML + Retrieval + NLI",
                **nli_metrics,
                "recall_at_k": round(recall_at_k, 4),
                "conflict_rate": round(conflict_flags / max(len(claims), 1), 4),
                "low_evidence_rate": round(low_evidence_flags / max(len(claims), 1), 4),
                "avg_latency_ms": round(nli_latency, 2),
                "note": "Distinguishes entailment, contradiction, and insufficient evidence.",
            },
            {
                "id": "full_hybrid",
                "name": "4. Full Hybrid (+ Explainer)",
                **nli_metrics,
                "recall_at_k": round(recall_at_k, 4),
                "citation_grounding_rate": round(cited_count / max(len(hybrid_slice), 1), 4),
                "explanation_sample_size": len(hybrid_slice),
                "providers_used": sorted(providers_used),
                "avg_latency_ms": round(hybrid_latency, 2),
                "note": "Explanation layer never overrides the NLI verdict; adds [E#] citations.",
            },
        ],
    }

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = ARTIFACTS_DIR / "ablation_results.json"
    with out_path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    logger.info("Ablation study saved to %s", out_path)
    print(json.dumps(report, indent=2))
    return report


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
    )
    run_ablation(top_k=5, limit=None)


if __name__ == "__main__":
    main()
