"""Unit tests for Phase 2 label mappings, normalization, and leakage detection."""

import pytest

from ml.src.label_mapping import (
    derive_scifact_label,
    find_cross_split_overlap,
    map_fever_label,
    map_liar_binary,
    normalize_claim_text,
)


def test_map_liar_binary_valid_labels() -> None:
    assert map_liar_binary("pants-fire") == 0
    assert map_liar_binary("FALSE") == 0
    assert map_liar_binary("mostly-true") == 1
    assert map_liar_binary(" true ") == 1


def test_map_liar_binary_rejects_unknown_label() -> None:
    with pytest.raises(ValueError, match="Unknown LIAR label"):
        map_liar_binary("maybe")


def test_map_fever_label_valid_and_invalid() -> None:
    assert map_fever_label("SUPPORTS") == "SUPPORTS"
    assert map_fever_label("REFUTES") == "REFUTES"
    assert map_fever_label("NOT ENOUGH INFO") == "NOT_ENOUGH_INFO"
    with pytest.raises(ValueError, match="Unknown FEVER label"):
        map_fever_label("PARTIAL")


def test_derive_scifact_label_handles_empty_consistent_and_conflicting() -> None:
    assert derive_scifact_label({}) == "NOT_ENOUGH_INFO"
    assert derive_scifact_label({"101": [{"sentences": [0], "label": "SUPPORT"}]}) == "SUPPORTS"
    assert derive_scifact_label({"202": [{"sentences": [1], "label": "CONTRADICT"}]}) == "REFUTES"

    with pytest.raises(ValueError, match="Conflicting SciFact labels"):
        derive_scifact_label(
            {
                "101": [{"sentences": [0], "label": "SUPPORT"}],
                "202": [{"sentences": [1], "label": "CONTRADICT"}],
            }
        )


def test_normalize_claim_text_and_cross_split_overlap() -> None:
    assert normalize_claim_text("  Vaccines, save lives! ") == "vaccines save lives"

    splits = {
        "train": ["Earth orbits the Sun.", "Water boils at 100C."],
        "dev": ["earth orbits the sun", "Mars is red."],
        "test": ["Cats are mammals."],
    }
    overlaps = find_cross_split_overlap(splits)
    assert overlaps == {
        "train_vs_dev": 1,
        "train_vs_test": 0,
        "dev_vs_test": 0,
    }
