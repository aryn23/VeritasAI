"""Download official public datasets (LIAR, SciFact, FEVER claims) safely."""

import logging
import tarfile
import zipfile
from pathlib import Path

import requests

from ml.src.config import DATASET_URLS, FEVER_DIR, LIAR_DIR, SCIFACT_DIR

logger = logging.getLogger(__name__)
REQUEST_TIMEOUT = 60
CHUNK_SIZE = 1024 * 64


def download_file(url: str, destination: Path) -> Path:
    """Stream a file from URL to destination if it does not already exist."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        logger.info("Skipping existing file: %s", destination)
        return destination

    logger.info("Downloading %s -> %s", url, destination)
    with requests.get(url, stream=True, timeout=REQUEST_TIMEOUT) as response:
        response.raise_for_status()
        temp_path = destination.with_suffix(destination.suffix + ".part")
        with temp_path.open("wb") as file_handle:
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if chunk:
                    file_handle.write(chunk)
        temp_path.replace(destination)
    logger.info("Saved %s (%.2f MB)", destination.name, destination.stat().st_size / 1e6)
    return destination


def safe_extract_zip(archive_path: Path, target_dir: Path) -> None:
    """Extract a ZIP archive while blocking path-traversal entries."""
    target_root = target_dir.resolve()
    with zipfile.ZipFile(archive_path, "r") as zf:
        for member in zf.infolist():
            member_path = (target_dir / member.filename).resolve()
            if not str(member_path).startswith(str(target_root)):
                raise ValueError(f"Unsafe zip member path blocked: {member.filename}")
        zf.extractall(target_dir)


def safe_extract_tar(archive_path: Path, target_dir: Path) -> None:
    """Extract a tar.gz archive safely using path validation."""
    target_root = target_dir.resolve()
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            member_path = (target_dir / member.name).resolve()
            if not str(member_path).startswith(str(target_root)):
                raise ValueError(f"Unsafe tar member path blocked: {member.name}")
        tf.extractall(target_dir)


def download_liar() -> None:
    """Download and extract the official LIAR dataset archive."""
    zip_path = LIAR_DIR / "liar_dataset.zip"
    download_file(DATASET_URLS["liar_zip"], zip_path)
    if not (LIAR_DIR / "train.tsv").exists():
        logger.info("Extracting LIAR archive...")
        safe_extract_zip(zip_path, LIAR_DIR)


def download_scifact() -> None:
    """Download and extract the official SciFact claims + corpus archive."""
    tar_path = SCIFACT_DIR / "data.tar.gz"
    download_file(DATASET_URLS["scifact_tar"], tar_path)
    if not (SCIFACT_DIR / "data" / "claims_train.jsonl").exists():
        logger.info("Extracting SciFact archive...")
        safe_extract_tar(tar_path, SCIFACT_DIR)


def download_fever_claims() -> None:
    """Download FEVER claim files (train + shared_task_dev).

    Note: The full Wikipedia dump (wiki-pages.zip, ~1.5 GB) is NOT downloaded here.
    We will selectively build our ChromaDB evidence corpus in Phase 5.
    """
    download_file(DATASET_URLS["fever_train"], FEVER_DIR / "train.jsonl")
    download_file(DATASET_URLS["fever_dev"], FEVER_DIR / "shared_task_dev.jsonl")


def main() -> None:
    """Download all three Phase 2 datasets."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
    )
    download_liar()
    download_scifact()
    download_fever_claims()
    logger.info("All Phase 2 datasets are ready.")


if __name__ == "__main__":
    main()
