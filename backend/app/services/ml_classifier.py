"""Loads the trained classical ML pipeline (LIAR TF-IDF baseline) for inference."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib

from app.core.config import PROJECT_ROOT

logger = logging.getLogger(__name__)
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "artifacts" / "liar_best_model.joblib"


@dataclass
class MLClassificationResult:
    """Output produced by the text-only ML baseline classifier."""

    label: str
    confidence: float
    model_name: str
    probabilities: dict[str, float]


class MLClassifierService:
    """Wraps a saved Scikit-learn / XGBoost Pipeline with safe lazy loading."""

    def __init__(self, model_path: Path = DEFAULT_MODEL_PATH) -> None:
        self.model_path = model_path
        self._bundle: dict[str, Any] | None = None

    def load(self) -> None:
        """Load the joblib model bundle from disk if available."""
        if not self.model_path.exists():
            logger.warning("ML model artifact not found at %s", self.model_path)
            return
        self._bundle = joblib.load(self.model_path)
        logger.info(
            "Loaded ML classifier '%s' from %s",
            self._bundle.get("model_name", "unknown"),
            self.model_path,
        )

    @property
    def is_loaded(self) -> bool:
        return self._bundle is not None

    def predict(self, claim_text: str) -> MLClassificationResult:
        """Classify a claim based on linguistic patterns alone (no evidence)."""
        if self._bundle is None:
            self.load()
        if self._bundle is None:
            return MLClassificationResult(
                label="unavailable",
                confidence=0.0,
                model_name="none",
                probabilities={},
            )

        pipeline = self._bundle["pipeline"]
        classes_map = self._bundle.get("classes", {"0": "unreliable", "1": "reliable"})
        model_name = str(self._bundle.get("model_name", "unknown"))

        proba = pipeline.predict_proba([claim_text])[0]
        pred_idx = int(proba.argmax())
        label = str(classes_map.get(str(pred_idx), str(pred_idx)))
        probabilities = {
            str(classes_map.get(str(i), str(i))): round(float(p), 4)
            for i, p in enumerate(proba)
        }
        return MLClassificationResult(
            label=label,
            confidence=round(float(proba[pred_idx]), 4),
            model_name=model_name,
            probabilities=probabilities,
        )
