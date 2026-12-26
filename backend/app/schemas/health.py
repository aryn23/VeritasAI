"""Pydantic response schema for the health check endpoint."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Structured status payload returned by GET /api/v1/health."""

    status: str = Field(..., examples=["ok"])
    service: str = Field(..., examples=["VeritasAI"])
    version: str = Field(..., examples=["0.1.0"])
    environment: str = Field(..., examples=["development"])
