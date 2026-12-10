"""Endpoint tests for the AI Service health contract."""

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import health_service


client = TestClient(app)


@pytest.mark.parametrize(
    "gemini_status",
    ["up", "down", "unknown"],
)
@pytest.mark.parametrize(
    "slm_status",
    ["up", "down", "unknown"],
)
def test_health_endpoint(
    monkeypatch,
    gemini_status,
    slm_status,
):
    gemini = AsyncMock(
        return_value=gemini_status
    )

    ollama = AsyncMock(
        return_value=slm_status
    )

    monkeypatch.setattr(
        health_service,
        "check_gemini",
        gemini,
    )

    monkeypatch.setattr(
        health_service,
        "check_ollama",
        ollama,
    )

    monkeypatch.setattr(
        health_service.config,
        "GEMINI_MODEL",
        "dummy-gemini-model",
    )

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
        "gemini": gemini_status,
        "slm": slm_status,
        "model": "dummy-gemini-model",
        "version": app.version,
    }

    gemini.assert_awaited_once()
    ollama.assert_awaited_once()


def test_health_openapi():
    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert "/health" in schema["paths"]

    health_operation = (
        schema["paths"]["/health"]["get"]
    )

    assert "200" in health_operation["responses"]

    response_schema = (
        health_operation["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema["$ref"] == (
        "#/components/schemas/HealthResponse"
    )