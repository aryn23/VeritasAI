"""Health check endpoint to confirm the API server is running."""

import logging

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.health import HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check API service health",
)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return basic service metadata confirming the API is reachable."""
    logger.debug("Health check requested")
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
    )
