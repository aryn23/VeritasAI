"""Audit schemas, class distributions, duplicates, and split leakage."""

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

from ml.src.config import (
    DATA_PROCESSED_DIR,
    FEVER_DIR,
    LIAR_COLUMNS,
    LIAR_DIR,
    SCIFACT_DIR,
)
from ml.src.label_mapping import (
    derive_scifact_label,
    find_cross_split_overlap,
    map_fever_label,
    map_liar_binary,
    normalize_claim_text,
)

logger = logging.getLogger(__name__)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a JSON Lines file into a list of dictionaries."""
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as file_handle:
        for line in file_handle:
            stripped = line.strip()
            if stripped:
                rows.append(json.loads(stripped))
    return rows


def _within_split_duplicates(texts: list[str]) -> int:
    """Count extra duplicate occurrences of normalized claim texts inside one split."""
    normalized = [normalize_claim_text(t) for t in texts if t and t.strip()]
    return len(normalized) - len(set(normalized))


def audit_liar() -> dict[str, Any]:
    """Audit the LIAR dataset (train, valid, test TSVs)."""
    split_files = {
        "train": LIAR_DIR / "train.tsv",
        "valid": LIAR_DIR / "valid.tsv",
        "test": LIAR_DIR / "test.tsv",
    }
    summary: dict[str, Any] = {"columns": LIAR_COLUMNS, "splits": {}}
    claim_texts: dict[str, list[str]] = {}

    for split_name, path in split_files.items():
        df = pd.read_csv(path, sep="\t", header=None, names=LIAR_COLUMNS, quoting=3)
        statements = df["statement"].fillna("").astype(str).tolist()
        claim_texts[split_name] = statements
        binary_counts = Counter(map_liar_binary(lbl) for lbl in df["label"])

        summary["splits"][split_name] = {
            "rows": int(len(df)),
            "label_counts": df["label"].value_counts().to_dict(),
            "binary_counts_0_unreliable_1_reliable": {
                str(k): int(v) for k, v in sorted(binary_counts.items())
            },
            "missing_values": {
                col: int(cnt) for col, cnt in df.isna().sum().items() if cnt > 0
            },
            "within_split_duplicate_statements": _within_split_duplicates(statements),
        }

    summary["cross_split_overlap"] = find_cross_split_overlap(claim_texts)
    return summary


def audit_scifact() -> dict[str, Any]:
    """Audit SciFact claims (train, dev, test) and abstract corpus."""
    data_root = SCIFACT_DIR / "data"
    corpus_rows = _read_jsonl(data_root / "corpus.jsonl")
    corpus_keys = sorted(corpus_rows[0].keys()) if corpus_rows else []

    split_files = {
        "train": data_root / "claims_train.jsonl",
        "dev": data_root / "claims_dev.jsonl",
        "test": data_root / "claims_test.jsonl",
    }
    summary: dict[str, Any] = {
        "corpus_documents": len(corpus_rows),
        "corpus_schema_keys": corpus_keys,
        "splits": {},
    }
    claim_texts: dict[str, list[str]] = {}

    for split_name, path in split_files.items():
        rows = _read_jsonl(path)
        schema_keys = sorted(rows[0].keys()) if rows else []
        claims = [row["claim"] for row in rows]
        claim_texts[split_name] = claims

        label_counts: Counter[str] = Counter()
        conflict_count = 0
        has_evidence_field = "evidence" in schema_keys
        if has_evidence_field:
            for row in rows:
                try:
                    label_counts[derive_scifact_label(row.get("evidence", {}))] += 1
                except ValueError:
                    conflict_count += 1

        summary["splits"][split_name] = {
            "rows": len(rows),
            "schema_keys": schema_keys,
            "derived_label_counts": dict(label_counts),
            "multi_doc_conflicting_claims": conflict_count,
            "within_split_duplicate_claims": _within_split_duplicates(claims),
            "note": "Unlabeled official test split" if not has_evidence_field else "",
        }

    summary["cross_split_overlap"] = find_cross_split_overlap(claim_texts)
    return summary


def audit_fever() -> dict[str, Any]:
    """Audit FEVER claim splits (train, shared_task_dev)."""
    split_files = {
        "train": FEVER_DIR / "train.jsonl",
        "dev": FEVER_DIR / "shared_task_dev.jsonl",
    }
    summary: dict[str, Any] = {"splits": {}}
    claim_texts: dict[str, list[str]] = {}

    for split_name, path in split_files.items():
        rows = _read_jsonl(path)
        schema_keys = sorted(rows[0].keys()) if rows else []
        claims = [row["claim"] for row in rows]
        claim_texts[split_name] = claims
        label_counts = Counter(map_fever_label(row["label"]) for row in rows)
        verifiable_counts = Counter(row.get("verifiable", "UNKNOWN") for row in rows)

        summary["splits"][split_name] = {
            "rows": len(rows),
            "schema_keys": schema_keys,
            "canonical_label_counts": dict(label_counts),
            "verifiable_counts": dict(verifiable_counts),
            "within_split_duplicate_claims": _within_split_duplicates(claims),
        }

    summary["cross_split_overlap"] = find_cross_split_overlap(claim_texts)
    return summary


def main() -> None:
    """Run full audit across LIAR, SciFact, and FEVER and save JSON summary."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
    )
    report = {
        "liar": audit_liar(),
        "scifact": audit_scifact(),
        "fever": audit_fever(),
    }

    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DATA_PROCESSED_DIR / "audit_summary.json"
    with output_path.open("w", encoding="utf-8") as file_handle:
        json.dump(report, file_handle, indent=2)

    logger.info("Audit complete! Report saved to %s", output_path)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
