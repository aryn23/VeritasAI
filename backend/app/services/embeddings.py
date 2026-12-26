"""Sentence Transformers wrapper for dense query & passage embeddings."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Lazily loads a local SentenceTransformer model and encodes normalized vectors."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model: Any = None

    def load(self) -> None:
        """Load the SentenceTransformer weights once into memory."""
        if self._model is not None:
            return
        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model: %s", self.model_name)
        self._model = SentenceTransformer(self.model_name)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Return L2-normalized embedding vectors for a batch of texts."""
        self.load()
        vectors = self._model.encode(
            texts,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        return vectors.tolist()

    def embed_query(self, query: str) -> list[float]:
        """Return a single normalized embedding vector for a claim query."""
        return self.embed_texts([query])[0]
