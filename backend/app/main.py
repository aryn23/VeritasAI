"""FastAPI application entry point for VeritasAI."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import init_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Run startup and shutdown tasks around the API lifecycle."""
    settings = get_settings()
    logger.info(
        "Starting %s v%s (%s environment)",
        settings.app_name,
        settings.app_version,
        settings.app_env,
    )
    try:
        init_db()
    except Exception as exc:
        logger.warning("Database initialization skipped/deferred: %s", exc)
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    application = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description=(
            "AI-Powered Misinformation Detection & Claim Verification System "
            "(ML + Sentence Transformers + ChromaDB + NLI + Groq)."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=settings.api_prefix)

    @application.get("/", tags=["Root"], summary="Root welcome message")
    def read_root() -> dict[str, str]:
        """Point users to the interactive API docs and health endpoint."""
        return {
            "service": settings.app_name,
            "docs": "/docs",
            "health": f"{settings.api_prefix}/health",
        }

    return application


app = create_app()
