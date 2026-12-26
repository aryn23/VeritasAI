"""Train and compare Logistic Regression, Random Forest, and XGBoost on LIAR."""

import json
import logging
import time
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from ml.src.config import PROJECT_ROOT
from ml.src.prepare_data import prepare_liar_splits

logger = logging.getLogger(__name__)
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"


def _evaluate_model(
    pipeline: Pipeline,
    x_data: Any,
    y_true: np.ndarray,
) -> dict[str, Any]:
    """Compute classification metrics and prediction latency."""
    start = time.perf_counter()
    y_pred = pipeline.predict(x_data)
    latency_ms = ((time.perf_counter() - start) / max(len(y_true), 1)) * 1000.0

    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_positive": round(float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "latency_ms_per_claim": round(latency_ms, 4),
        "classification_report": classification_report(
            y_true,
            y_pred,
            target_names=["unreliable", "reliable"],
            output_dict=True,
            zero_division=0,
        ),
    }


def _build_models(scale_pos_weight: float) -> dict[str, Pipeline]:
    """Construct leak-free TF-IDF + classifier pipelines.

    Fitting TF-IDF strictly inside Pipeline ensures test vocabulary never leaks into training.
    """
    def make_tfidf() -> TfidfVectorizer:
        return TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=15000,
            min_df=2,
            sublinear_tf=True,
            strip_accents="unicode",
        )

    return {
        "logistic_regression": Pipeline(
            [
                ("tfidf", make_tfidf()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        C=1.0,
                        random_state=42,
                    ),
                ),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("tfidf", make_tfidf()),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=200,
                        max_depth=30,
                        class_weight="balanced",
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "xgboost": Pipeline(
            [
                ("tfidf", make_tfidf()),
                (
                    "clf",
                    XGBClassifier(
                        n_estimators=200,
                        max_depth=5,
                        learning_rate=0.1,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        scale_pos_weight=scale_pos_weight,
                        eval_metric="logloss",
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def train_and_select() -> dict[str, Any]:
    """Train all 3 models, select winner on validation macro-F1, and evaluate on test."""
    splits = prepare_liar_splits()
    x_train = splits["train"]["statement"].tolist()
    y_train = splits["train"]["binary_label"].to_numpy()
    x_valid = splits["valid"]["statement"].tolist()
    y_valid = splits["valid"]["binary_label"].to_numpy()
    x_test = splits["test"]["statement"].tolist()
    y_test = splits["test"]["binary_label"].to_numpy()

    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos_weight = neg_count / max(pos_count, 1)

    models = _build_models(scale_pos_weight=scale_pos_weight)
    results: dict[str, Any] = {}
    trained_pipelines: dict[str, Pipeline] = {}

    for name, pipeline in models.items():
        logger.info("Training %s...", name)
        t0 = time.perf_counter()
        pipeline.fit(x_train, y_train)
        fit_seconds = time.perf_counter() - t0

        valid_metrics = _evaluate_model(pipeline, x_valid, y_valid)
        test_metrics = _evaluate_model(pipeline, x_test, y_test)
        trained_pipelines[name] = pipeline

        results[name] = {
            "train_seconds": round(fit_seconds, 2),
            "validation": valid_metrics,
            "test": test_metrics,
        }
        logger.info(
            "%s | valid F1=%.4f acc=%.4f | test F1=%.4f acc=%.4f (%.2fs)",
            name,
            valid_metrics["f1_macro"],
            valid_metrics["accuracy"],
            test_metrics["f1_macro"],
            test_metrics["accuracy"],
            fit_seconds,
        )

    best_name = max(results, key=lambda n: results[n]["validation"]["f1_macro"])
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACTS_DIR / "liar_best_model.joblib"
    joblib.dump(
        {
            "model_name": best_name,
            "pipeline": trained_pipelines[best_name],
            "classes": {"0": "unreliable", "1": "reliable"},
            "dataset": "LIAR (binary, leak-free, text-only)",
        },
        model_path,
    )

    summary = {
        "dataset": "LIAR (binary, leak-free, text-only)",
        "split_sizes": {
            "train": len(y_train),
            "valid": len(y_valid),
            "test": len(y_test),
        },
        "selection_metric": "validation.f1_macro",
        "best_model": best_name,
        "best_model_artifact": str(model_path.relative_to(PROJECT_ROOT)),
        "models": results,
    }
    metrics_path = ARTIFACTS_DIR / "ml_metrics.json"
    with metrics_path.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    logger.info("Best model: %s -> saved to %s", best_name, model_path)
    return summary


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
    )
    train_and_select()


if __name__ == "__main__":
    main()
