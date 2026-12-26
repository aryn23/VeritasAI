"""Persistent ChromaDB client for semantic evidence storage and retrieval."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb

from app.core.config import PROJECT_ROOT
from app.services.embeddings import EmbeddingService

logger = logging.getLogger(__name__)


@dataclass
class RetrievedPassage:
    """One evidence passage returned by ChromaDB semantic search."""

    evidence_id: str
    text: str
    similarity_score: float
    dataset: str
    doc_id: str
    title: str
    source_type: str
    metadata: dict[str, Any]


class VectorStoreService:
    """Queries the persistent ChromaDB evidence collection (cosine space)."""

    def __init__(
        self,
        persist_dir: Path | str,
        collection_name: str,
        embedding_service: EmbeddingService,
    ) -> None:
        path = Path(persist_dir)
        self.persist_dir = path if path.is_absolute() else PROJECT_ROOT / path
        self.collection_name = collection_name
        self.embedding_service = embedding_service
        self._client: Any = None
        self._collection: Any = None

    def connect(self) -> None:
        """Open persistent ChromaDB client and fetch the evidence collection."""
        if self._collection is not None:
            return
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "Connected to ChromaDB '%s' (%d documents)",
            self.collection_name,
            self._collection.count(),
        )

    def document_count(self) -> int:
        """Return total number of indexed evidence documents."""
        self.connect()
        return int(self._collection.count())

    def search(
        self,
        query: str,
        top_k: int = 5,
        dataset_filter: str | None = None,
        min_similarity: float = 0.0,
    ) -> list[RetrievedPassage]:
        """Retrieve top-K semantically similar evidence passages with optional filter."""
        self.connect()
        if self._collection.count() == 0:
            return []

        query_embedding = self.embedding_service.embed_query(query)
        where_clause = {"dataset": dataset_filter} if dataset_filter else None

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self._collection.count()),
            where=where_clause,
            include=["documents", "metadatas", "distances"],
        )

        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        passages: list[RetrievedPassage] = []
        seen_ids: set[str] = set()
        for ev_id, text, meta, dist in zip(ids, docs, metas, distances):
            if ev_id in seen_ids:
                continue
            seen_ids.add(ev_id)
            # ChromaDB cosine distance is (1 - cosine_similarity).
            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            if similarity < min_similarity:
                continue
            meta = meta or {}
            passages.append(
                RetrievedPassage(
                    evidence_id=str(ev_id),
                    text=str(text),
                    similarity_score=round(similarity, 4),
                    dataset=str(meta.get("dataset", "unknown")),
                    doc_id=str(meta.get("doc_id", "")),
                    title=str(meta.get("title", "Untitled document")),
                    source_type=str(meta.get("source_type", "unknown")),
                    metadata=meta,
                )
            )
        return passages
