"""Lazy singleton container holding shared ML, ChromaDB, NLI, and LLM services."""

from functools import lru_cache

from app.core.config import get_settings
from app.services.embeddings import EmbeddingService
from app.services.llm_explainer import LLMExplainerService
from app.services.ml_classifier import MLClassifierService
from app.services.nli_verifier import NLIVerifierService
from app.services.vector_store import VectorStoreService
from app.services.verification_engine import VerificationEngine


@lru_cache
def get_ml_classifier() -> MLClassifierService:
    """Return shared ML baseline classifier."""
    return MLClassifierService()


@lru_cache
def get_embedding_service() -> EmbeddingService:
    """Return shared local SentenceTransformer encoder."""
    return EmbeddingService(model_name="all-MiniLM-L6-v2")


@lru_cache
def get_vector_store() -> VectorStoreService:
    """Return shared persistent ChromaDB vector store."""
    settings = get_settings()
    return VectorStoreService(
        persist_dir=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection_name,
        embedding_service=get_embedding_service(),
    )


@lru_cache
def get_nli_verifier() -> NLIVerifierService:
    """Return shared Hugging Face NLI cross-encoder service."""
    return NLIVerifierService()


@lru_cache
def get_llm_explainer() -> LLMExplainerService:
    """Return shared Groq explainer with automatic deterministic fallback."""
    settings = get_settings()
    return LLMExplainerService.from_settings(
        llm_provider=settings.llm_provider,
        groq_api_key=settings.groq_api_key,
        groq_model=settings.groq_model,
    )


def get_verification_engine() -> VerificationEngine:
    """Assemble the hybrid verification engine from shared singleton services."""
    return VerificationEngine(
        ml_classifier=get_ml_classifier(),
        vector_store=get_vector_store(),
        nli_verifier=get_nli_verifier(),
        explainer=get_llm_explainer(),
    )
