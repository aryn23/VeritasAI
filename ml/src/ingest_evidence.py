"""Ingest real SciFact scientific abstracts into persistent ChromaDB."""

import json
import logging
from pathlib import Path
from typing import Any

import chromadb
from sentence_transformers import SentenceTransformer

from ml.src.config import DATA_DIR, SCIFACT_DIR

logger = logging.getLogger(__name__)

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
CHROMA_PERSIST_DIR = DATA_DIR / "chroma_db"
COLLECTION_NAME = "veritas_evidence"
BATCH_SIZE = 128


def load_scifact_corpus(corpus_path: Path) -> list[dict[str, Any]]:
    """Load real SciFact abstracts with deduplication by doc_id."""
    seen_ids: set[str] = set()
    documents: list[dict[str, Any]] = []

    with corpus_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            doc_id = str(row["doc_id"])
            if doc_id in seen_ids:
                continue
            seen_ids.add(doc_id)

            title = str(row.get("title", "")).strip()
            sentences = [s.strip() for s in row.get("abstract", []) if str(s).strip()]
            abstract_text = " ".join(sentences)
            if not abstract_text:
                continue

            full_text = f"{title}. {abstract_text}" if title else abstract_text
            documents.append(
                {
                    "id": f"scifact:{doc_id}",
                    "text": full_text,
                    "metadata": {
                        "dataset": "scifact",
                        "doc_id": doc_id,
                        "title": title[:300],
                        "structured": bool(row.get("structured", False)),
                        "sentence_count": len(sentences),
                        "source_type": "s2orc_scifact_abstract",
                    },
                }
            )
    return documents


def ingest_corpus(
    persist_dir: Path = CHROMA_PERSIST_DIR,
    collection_name: str = COLLECTION_NAME,
    model_name: str = EMBEDDING_MODEL_NAME,
) -> int:
    """Embed and idempotently upsert SciFact abstracts into ChromaDB."""
    corpus_path = SCIFACT_DIR / "data" / "corpus.jsonl"
    if not corpus_path.exists():
        raise FileNotFoundError(
            f"SciFact corpus not found at {corpus_path}. Run ml.src.download_datasets first."
        )

    docs = load_scifact_corpus(corpus_path)
    logger.info("Loaded %d unique SciFact documents", len(docs))

    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    logger.info("Loading SentenceTransformer model: %s", model_name)
    encoder = SentenceTransformer(model_name)

    for start in range(0, len(docs), BATCH_SIZE):
        batch = docs[start : start + BATCH_SIZE]
        texts = [item["text"] for item in batch]
        ids = [item["id"] for item in batch]
        metadatas = [item["metadata"] for item in batch]

        embeddings = encoder.encode(
            texts,
            batch_size=BATCH_SIZE,
            show_progress_bar=False,
            normalize_embeddings=True,
        ).tolist()

        # Upsert guarantees idempotency — re-running never creates duplicate documents.
        collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        if (start // BATCH_SIZE) % 10 == 0 or start + BATCH_SIZE >= len(docs):
            logger.info("Upserted %d / %d documents", min(start + BATCH_SIZE, len(docs)), len(docs))

    final_count = collection.count()
    logger.info("ChromaDB collection '%s' now holds %d documents", collection_name, final_count)
    return final_count


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
    )
    ingest_corpus()


if __name__ == "__main__":
    main()
