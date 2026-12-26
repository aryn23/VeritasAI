"""Central API router that registers all versioned route modules."""

from fastapi import APIRouter

from app.api.routes import analytics, claims, evidence, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(claims.router)
api_router.include_router(evidence.router)
api_router.include_router(analytics.router)
