"""Claim text cleaning, validation, and normalization helpers."""

import re

_WHITESPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s]")

MAX_CLAIM_LENGTH = 2000
MIN_CLAIM_LENGTH = 5


def clean_claim_text(text: str) -> str:
    """Trim and collapse excessive whitespace while preserving claim semantics."""
    cleaned = _WHITESPACE_RE.sub(" ", text.strip())
    return cleaned


def normalize_for_lookup(text: str) -> str:
    """Produce a lowercase, punctuation-free key for duplicate detection."""
    lowered = text.lower().strip()
    no_punct = _PUNCT_RE.sub("", lowered)
    return _WHITESPACE_RE.sub(" ", no_punct).strip()
