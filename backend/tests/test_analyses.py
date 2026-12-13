"""Gap analysis checks: scoring, overrides and API contract."""

from fastapi.testclient import TestClient

SKILLS = [
    {"skill_id": 13, "name": "Docker", "level": 4},
    {"skill_id": 88, "name": "Kubernetes", "level": 4},
    {"skill_id": 17, "name": "AWS", "level": 2},
]


def create_profile(client: TestClient, **overrides: object) -> int:
    body: dict[str, object] = {
        "goal_id": "aws-foundations",
        "goal_title": "Deploy AWS foundations with Terraform",
        "skills": SKILLS,
        "from_zero": False,
    }
    body.update(overrides)
    response = client.post("/api/profiles", json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def create_analysis(client: TestClient, profile_id: int) -> dict:
    response = client.post("/api/analyses", json={"profile_id": profile_id})
    assert response.status_code == 201, response.text
    return response.json()


def by_code(analysis: dict) -> dict[str, dict]:
    return {concept["code"]: concept for concept in analysis["concepts"]}


def test_analysis_scores_every_concept(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    summary = analysis["summary"]
    concepts = by_code(analysis)

    assert len(analysis["concepts"]) == 23
    assert summary["total_concepts"] == 23
    assert summary["skipped"] + summary["brushup"] + summary["learn"] == 23
    assert analysis["model"] == "deterministic-v1"

    # Docker level 4 maps cleanly onto terraform init.
    assert concepts["TF-05"]["status"] == "skip"
    assert concepts["TF-05"]["source_skill"] == "Docker"
    assert concepts["TF-05"]["confidence"] == "high"


def test_docker_and_kubernetes_produce_real_skips(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    summary = analysis["summary"]

    assert summary["skipped"] >= 4
    assert summary["brushup"] >= 1
    assert summary["learn"] >= 1
    assert summary["estimated_minutes"] < summary["total_minutes"]
    assert summary["minutes_saved"] == summary["total_minutes"] - summary["estimated_minutes"]


def test_from_zero_marks_everything_as_learn(client: TestClient) -> None:
    analysis = create_analysis(
        client,
        create_profile(client, skills=[], from_zero=True),
    )
    summary = analysis["summary"]

    assert summary["skipped"] == 0
    assert summary["brushup"] == 0
    assert summary["learn"] == 23
    assert summary["estimated_minutes"] == summary["total_minutes"]
    assert {concept["status"] for concept in analysis["concepts"]} == {"learn"}


def test_missing_profile_returns_404(client: TestClient) -> None:
    assert client.post("/api/analyses", json={"profile_id": 999}).status_code == 404


def test_unknown_analysis_returns_404(client: TestClient) -> None:
    assert client.get("/api/analyses/999").status_code == 404


def test_override_updates_status_and_summary(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    before = analysis["summary"]
    concept = by_code(analysis)["AW-05"]
    assert concept["status"] == "learn"

    response = client.patch(
        f"/api/analyses/{analysis['id']}/concepts/AW-05",
        json={"status": "skip"},
    )
    assert response.status_code == 200

    updated = response.json()
    changed = by_code(updated)["AW-05"]
    assert changed["status"] == "skip"
    assert changed["overridden"] is True
    assert updated["summary"]["skipped"] == before["skipped"] + 1
    assert updated["summary"]["learn"] == before["learn"] - 1
    assert updated["summary"]["estimated_minutes"] < before["estimated_minutes"]


def test_exclude_and_restore_concept(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    before = analysis["summary"]

    excluded = client.patch(
        f"/api/analyses/{analysis['id']}/concepts/TF-01",
        json={"excluded": True},
    ).json()
    assert excluded["summary"]["excluded"] == before["excluded"] + 1
    assert excluded["summary"]["estimated_minutes"] <= before["estimated_minutes"]
    assert by_code(excluded)["TF-01"]["excluded"] is True
    assert by_code(excluded)["TF-01"]["overridden"] is True

    restored = client.patch(
        f"/api/analyses/{analysis['id']}/concepts/TF-01",
        json={"excluded": False},
    ).json()
    assert restored["summary"]["excluded"] == before["excluded"]
    assert by_code(restored)["TF-01"]["excluded"] is False


def test_patch_requires_status_or_excluded(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))

    response = client.patch(f"/api/analyses/{analysis['id']}/concepts/TF-01", json={})

    assert response.status_code == 422


def test_patch_unknown_analysis_or_concept_returns_404(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))

    assert (
        client.patch("/api/analyses/999/concepts/TF-01", json={"status": "skip"}).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/analyses/{analysis['id']}/concepts/NOPE",
            json={"status": "skip"},
        ).status_code
        == 404
    )


def test_prerequisite_codes_are_returned_in_order(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    concepts = by_code(analysis)

    assert concepts["TF-01"]["prerequisites"] == []
    assert concepts["TF-05"]["prerequisites"] == ["TF-02", "TF-04"]
    assert [concept["code"] for concept in analysis["concepts"]][:3] == ["TF-01", "TF-02", "TF-03"]


def test_openapi_document_lists_analysis_endpoints(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()

    assert "/api/profiles" in spec["paths"]
    assert "/api/analyses" in spec["paths"]
    assert "/api/analyses/{analysis_id}/concepts/{concept_code}" in spec["paths"]
