"""Skill catalog endpoint checks."""

from fastapi.testclient import TestClient


def test_catalog_has_all_skills(client: TestClient) -> None:
    body = client.get("/api/skills").json()

    assert body["total"] == 100
    assert len(body["items"]) == 100


def test_children_of_sql_are_returned(client: TestClient) -> None:
    body = client.get("/api/skills", params={"parent_id": 92}).json()

    names = {item["name"] for item in body["items"]}
    assert body["total"] == 5
    assert {"PostgreSQL", "MySQL", "SQLite", "MSSQL", "Oracle"} <= names


def test_search_is_case_insensitive(client: TestClient) -> None:
    body = client.get("/api/skills", params={"q": "terraform"}).json()

    assert [item["name"] for item in body["items"]] == ["Terraform"]


def test_get_one_skill(client: TestClient) -> None:
    body = client.get("/api/skills/152").json()

    assert body == {"id": 152, "name": "Terraform", "parent_id": 177}


def test_unknown_skill_returns_404(client: TestClient) -> None:
    response = client.get("/api/skills/99999")

    assert response.status_code == 404


def test_openapi_document_lists_endpoints(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()

    assert "/health" in spec["paths"]
    assert "/api/skills" in spec["paths"]
    assert "/api/skills/{skill_id}" in spec["paths"]
