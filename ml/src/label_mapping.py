"""Explicit label mappings, text normalization, and leakage detection helpers.

Design principle:
- LIAR measures political truthfulness on a 6-point scale WITHOUT an evidence corpus.
- FEVER and SciFact measure evidence-based verification (3-way stance labels).
We NEVER silently merge LIAR into FEVER/SciFact labels.
"""

import re
from collections.abc import Iterable

# Canonical 3-way verification labels (used for FEVER / SciFact evidence verification)
VERIFICATION_LABELS = ("SUPPORTS", "REFUTES", "NOT_ENOUGH_INFO")

# LIAR 6-class -> binary mapping for baseline ML text-only experiments (Phase 3).
# Deliberately excludes nothing silently: "half-true" is explicitly mapped to "unreliable"
# or can be dropped in a separate experiment — documented in docs/datasets.md.
LIAR_SIX_TO_BINARY: dict[str, int] = {
    "pants-fire": 0,   # False / unreliable
    "false": 0,
    "barely-true": 0,
    "half-true": 0,
    "mostly-true": 1,  # Mostly reliable / true
    "true": 1,
}

# Strict FEVER -> canonical label mapping
FEVER_TO_CANONICAL: dict[str, str] = {
    "SUPPORTS": "SUPPORTS",
    "REFUTES": "REFUTES",
    "NOT ENOUGH INFO": "NOT_ENOUGH_INFO",
}

# Strict SciFact -> canonical label mapping
# Note: SciFact represents "NOT_ENOUGH_INFO" as an empty evidence dict ({}).
SCIFACT_TO_CANONICAL: dict[str, str] = {
    "SUPPORT": "SUPPORTS",
    "CONTRADICT": "REFUTES",
    "NOINFO": "NOT_ENOUGH_INFO",
}

_WHITESPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s]")


def map_liar_binary(label: str) -> int:
    """Map a raw LIAR label to binary (0=unreliable, 1=reliable)."""
    cleaned = label.strip().lower()
    if cleaned not in LIAR_SIX_TO_BINARY:
        raise ValueError(f"Unknown LIAR label: {label!r}")
    return LIAR_SIX_TO_BINARY[cleaned]


def map_fever_label(label: str) -> str:
    """Map a raw FEVER label to a canonical 3-way verification label."""
    cleaned = label.strip().upper()
    if cleaned not in FEVER_TO_CANONICAL:
        raise ValueError(f"Unknown FEVER label: {label!r}")
    return FEVER_TO_CANONICAL[cleaned]


def derive_scifact_label(evidence: dict[str, list[dict]]) -> str:
    """Derive a single canonical claim label from a SciFact evidence dict.

    Raises ValueError if the same claim contains conflicting labels across documents,
    forcing callers to handle multi-document conflicts explicitly rather than hiding them.
    """
    if not evidence:
        return "NOT_ENOUGH_INFO"

    labels: set[str] = set()
    for annotations in evidence.values():
        for entry in annotations:
            raw_label = entry.get("label", "").strip().upper()
            if raw_label not in SCIFACT_TO_CANONICAL:
                raise ValueError(f"Unknown SciFact label: {raw_label!r}")
            labels.add(SCIFACT_TO_CANONICAL[raw_label])

    if len(labels) == 1:
        return next(iter(labels))
    if len(labels) == 0:
        return "NOT_ENOUGH_INFO"
    raise ValueError(f"Conflicting SciFact labels in one claim: {sorted(labels)}")


def normalize_claim_text(text: str) -> str:
    """Lowercase, strip punctuation, and collapse spaces for duplicate/leakage checks."""
    lowered = text.lower().strip()
    no_punct = _PUNCT_RE.sub("", lowered)
    return _WHITESPACE_RE.sub(" ", no_punct).strip()


def find_cross_split_overlap(
    splits: dict[str, Iterable[str]],
) -> dict[str, int]:
    """Count normalized exact-text overlaps between every pair of dataset splits."""
    normalized_sets: dict[str, set[str]] = {
        name: {normalize_claim_text(text) for text in texts if text and text.strip()}
        for name, texts in splits.items()
    }

    split_names = list(normalized_sets.keys())
    overlaps: dict[str, int] = {}
    for i, name_a in enumerate(split_names):
        for name_b in split_names[i + 1 :]:
            pair_key = f"{name_a}_vs_{name_b}"
            overlaps[pair_key] = len(normalized_sets[name_a] & normalized_sets[name_b])
    return overlaps
