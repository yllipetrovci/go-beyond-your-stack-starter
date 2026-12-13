"""Profile persistence checks."""

from fastapi.testclient import TestClient


def payload(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "name": "Sam",
        "goal_id": "aws-foundations",
        "goal_title": "Deploy AWS foundations with Terraform",
        "goal_detail": "VPC, subnet, SG, EC2, S3",
        "from_zero": False,
        "notes": "I run Docker Compose daily.",
        "skills": [
            {"skill_id": 13, "name": "Docker", "level": 4},
            {"skill_id": 88, "name": "Kubernetes", "level": 4},
        ],
    }
    base.update(overrides)
    return base


def test_create_and_read_profile(client: TestClient) -> None:
    created = client.post("/api/profiles", json=payload())

    assert created.status_code == 201
    body = created.json()
    assert body["id"] >= 1
    assert body["goal_title"] == "Deploy AWS foundations with Terraform"
    assert [skill["name"] for skill in body["skills"]] == ["Docker", "Kubernetes"]
    assert body["skills"][0]["source"] == "catalog"

    fetched = client.get(f"/api/profiles/{body['id']}")

    assert fetched.status_code == 200
    assert fetched.json() == body


def test_unknown_skill_id_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/profiles",
        json=payload(skills=[{"skill_id": 99999, "name": "Nope", "level": 3}]),
    )

    assert response.status_code == 422
    assert "99999" in response.json()["detail"]


def test_free_text_skill_without_catalog_id_is_kept(client: TestClient) -> None:
    response = client.post(
        "/api/profiles",
        json=payload(skills=[{"skill_id": None, "name": "Ansible", "level": 2}]),
    )

    assert response.status_code == 201
    skill = response.json()["skills"][0]
    assert skill["name"] == "Ansible"
    assert skill["skill_id"] is None
    assert skill["source"] == "free_text"


def test_duplicate_catalog_skills_are_collapsed(client: TestClient) -> None:
    response = client.post(
        "/api/profiles",
        json=payload(
            skills=[
                {"skill_id": 13, "name": "Docker", "level": 2},
                {"skill_id": 13, "name": "Docker", "level": 5},
            ]
        ),
    )

    assert response.status_code == 201
    assert len(response.json()["skills"]) == 1


def test_missing_profile_returns_404(client: TestClient) -> None:
    assert client.get("/api/profiles/999").status_code == 404
