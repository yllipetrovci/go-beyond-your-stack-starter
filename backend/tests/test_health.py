"""Health endpoint checks."""

from fastapi.testclient import TestClient


def test_health_reports_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["name"] == "Bridgeform API"
    assert body["llm"] in {"configured", "unconfigured"}
    assert body["tracing"] in {"configured", "unconfigured"}


def test_health_never_exposes_secrets(client: TestClient) -> None:
    body = client.get("/health").text.lower()

    assert "api_key" not in body
    assert "secret" not in body
