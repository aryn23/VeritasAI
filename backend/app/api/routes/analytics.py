"""Analytics endpoint combining live DB stats with saved experiment metrics."""

import json
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT
from app.db.models import Claim, VerificationResult
from app.db.session import get_db

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _load_json_if_exists(relative_path: str) -> dict[str, Any] | None:
    path = PROJECT_ROOT / relative_path
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@router.get("/summary")
def get_analytics_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return live database counts plus Phase 3 ML and Phase 9 ablation benchmarks."""
    total_claims = db.query(func.count(Claim.id)).scalar() or 0
    total_verified = db.query(func.count(VerificationResult.id)).scalar() or 0
    conflict_count = (
        db.query(func.count(VerificationResult.id))
        .filter(VerificationResult.has_conflict.is_(True))
        .scalar()
        or 0
    )
    avg_latency = db.query(func.avg(VerificationResult.latency_ms)).scalar()

    verdict_rows = (
        db.query(VerificationResult.verdict, func.count(VerificationResult.id))
        .group_by(VerificationResult.verdict)
        .all()
    )
    verdict_distribution = {str(v): int(c) for v, c in verdict_rows}

    return {
        "database_stats": {
            "total_claims": int(total_claims),
            "total_verified": int(total_verified),
            "conflict_count": int(conflict_count),
            "avg_latency_ms": round(float(avg_latency), 2) if avg_latency is not None else 0.0,
            "verdict_distribution": verdict_distribution,
        },
        "ml_benchmarks": _load_json_if_exists("ml/artifacts/ml_metrics.json"),
        "ablation_study": _load_json_if_exists("ml/artifacts/ablation_results.json"),
    }
