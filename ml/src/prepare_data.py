"""Leak-free dataset preparation for LIAR binary classification (Phase 3)."""

import logging
from pathlib import Path

import pandas as pd

from ml.src.config import DATA_PROCESSED_DIR, LIAR_COLUMNS, LIAR_DIR
from ml.src.label_mapping import map_liar_binary, normalize_claim_text

logger = logging.getLogger(__name__)


def load_liar_split(path: Path) -> pd.DataFrame:
    """Load one LIAR TSV split using QUOTE_NONE to avoid broken quotes."""
    df = pd.read_csv(path, sep="\t", header=None, names=LIAR_COLUMNS, quoting=3)
    df["statement"] = df["statement"].fillna("").astype(str).str.strip()
    df["binary_label"] = df["label"].map(map_liar_binary)
    df["norm_text"] = df["statement"].map(normalize_claim_text)
    return df[df["norm_text"].str.len() > 0].copy()


def prepare_liar_splits() -> dict[str, pd.DataFrame]:
    """Build clean, leak-free train/valid/test splits for Track A ML models.

    Rules:
    - Never use speaker history count columns (would leak & won't exist at inference).
    - Drop within-split duplicate statements inside train.
    - Remove any normalized claim from train that also appears in valid or test.
    """
    train_df = load_liar_split(LIAR_DIR / "train.tsv")
    valid_df = load_liar_split(LIAR_DIR / "valid.tsv")
    test_df = load_liar_split(LIAR_DIR / "test.tsv")

    valid_texts = set(valid_df["norm_text"])
    test_texts = set(test_df["norm_text"])
    eval_texts = valid_texts | test_texts

    before = len(train_df)
    train_df = train_df.drop_duplicates(subset=["norm_text"]).copy()
    after_dedup = len(train_df)
    train_df = train_df[~train_df["norm_text"].isin(eval_texts)].copy()
    after_leak_removal = len(train_df)

    logger.info(
        "LIAR train cleanup: %d -> %d (deduped) -> %d (eval overlaps removed)",
        before,
        after_dedup,
        after_leak_removal,
    )

    out_dir = DATA_PROCESSED_DIR / "liar"
    out_dir.mkdir(parents=True, exist_ok=True)
    cols = ["id", "statement", "label", "binary_label", "subject", "context"]
    train_df[cols].to_csv(out_dir / "train_clean.csv", index=False)
    valid_df[cols].to_csv(out_dir / "valid_clean.csv", index=False)
    test_df[cols].to_csv(out_dir / "test_clean.csv", index=False)

    return {"train": train_df, "valid": valid_df, "test": test_df}


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
    )
    splits = prepare_liar_splits()
    for name, df in splits.items():
        logger.info("Prepared %s: %d rows", name, len(df))


if __name__ == "__main__":
    main()
