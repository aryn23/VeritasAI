"""Paths, official dataset URLs, and schema constants for Phase 2."""

from pathlib import Path

# config.py -> src/ -> ml/ -> VeritasAI/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DATA_RAW_DIR = DATA_DIR / "raw"
DATA_PROCESSED_DIR = DATA_DIR / "processed"

LIAR_DIR = DATA_RAW_DIR / "liar"
SCIFACT_DIR = DATA_RAW_DIR / "scifact"
FEVER_DIR = DATA_RAW_DIR / "fever"

# Official public dataset download URLs
DATASET_URLS = {
    "liar_zip": "https://sites.cs.ucsb.edu/~william/data/liar_dataset.zip",
    "scifact_tar": "https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz",
    "fever_train": "https://fever.ai/download/fever/train.jsonl",
    "fever_dev": "https://fever.ai/download/fever/shared_task_dev.jsonl",
}

# LIAR TSV files ship without header rows; column order comes from the dataset README.
LIAR_COLUMNS = [
    "id",
    "label",
    "statement",
    "subject",
    "speaker",
    "speaker_job",
    "state_info",
    "party_affiliation",
    "barely_true_counts",
    "false_counts",
    "half_true_counts",
    "mostly_true_counts",
    "pants_on_fire_counts",
    "context",
]
