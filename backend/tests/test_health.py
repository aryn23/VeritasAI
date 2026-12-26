"""Unit tests for Phase 1 FastAPI foundation and health endpoints."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app

client = TestClient(app)


def test_root_returns_links() -> None:
    """Root endpoint should return service metadata and docs/health links."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "VeritasAI"
    assert data["docs"] == "/docs"
    assert data["health"] == "/api/v1/health"


def test_health_check_returns_ok_schema() -> None:
    """Health endpoint should return HTTP 200 with expected fields."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "VeritasAI"
    assert "version" in data
    assert "environment" in data


def test_cors_origin_list_parses_comma_separated_values() -> None:
    """Settings helper should split and trim comma-separated origins."""
    settings = Settings(cors_origins="http://localhost:5173, https://example.com ")
    assert settings.cors_origin_list == [
        "http://localhost:5173",
        "https://example.com",
    ]
