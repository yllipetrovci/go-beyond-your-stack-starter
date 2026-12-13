"""Maturity, bridge and agent checks for the redesigned concept model."""

from fastapi.testclient import TestClient

SKILLS = [
    {"skill_id": 9, "name": "React.js", "level": 4},
    {"skill_id": 26, "name": "TypeScript", "level": 4},
]


def create_profile(client: TestClient, **overrides: object) -> int:
    body: dict[str, object] = {
        "goal_id": "aws-foundations",
        "goal_title": "Deploy AWS foundations with Terraform",
        "stack_id": "typescript",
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


def test_stacks_and_bridge_are_available(client: TestClient) -> None:
    stacks = client.get("/api/stacks").json()["items"]
    assert {stack["id"] for stack in stacks} == {
        "typescript",
        "python",
        "java",
        "csharp",
        "docker",
    }

    bridge = client.get("/api/concepts/TF-07/bridge", params={"stack": "python"}).json()
    assert bridge["code"] == "TF-07"
    assert bridge["anchor"]["stack_id"] == "python"
    assert "ledger" in bridge["anchor"]["note"].lower()
    assert bridge["boundary"]


def test_concepts_list_covers_the_whole_graph(client: TestClient) -> None:
    body = client.get("/api/concepts", params={"stack": "typescript"}).json()
    assert body["stack_id"] == "typescript"
    assert len(body["items"]) == 23
    assert all(item["idea"] for item in body["items"])


def test_react_background_transfers_maturity_and_skips(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    concepts = by_code(analysis)

    # React level 4 maps onto declarative concepts strongly enough to skip.
    assert analysis["stack_id"] == "typescript"
    assert concepts["TF-08"]["status"] == "skip"
    assert concepts["TF-08"]["start_maturity"] == concepts["TF-08"]["target_maturity"]
    assert concepts["TF-08"]["anchor_label"]

    # A concept with no matching rule still has a target to climb toward.
    assert concepts["AW-02"]["start_maturity"] == 0
    assert concepts["AW-02"]["target_maturity"] == 3
    assert concepts["AW-02"]["progress"] == 0


def test_summary_reports_maturity_and_progress(client: TestClient) -> None:
    summary = create_analysis(client, create_profile(client))["summary"]

    assert 0 <= summary["start_maturity"] <= summary["target_maturity"] <= 5
    assert 0 <= summary["progress_pct"] <= 100
    assert summary["remaining_minutes"] <= summary["estimated_minutes"]


def test_progress_advances_maturity_and_survives_reload(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    concept = by_code(analysis)["TF-06"]
    before = analysis["summary"]["current_maturity"]

    response = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-06/progress",
        json={"delta": 1},
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    changed = by_code(updated)["TF-06"]

    assert changed["current_maturity"] == min(
        concept["current_maturity"] + 1, concept["target_maturity"]
    )
    assert updated["summary"]["current_maturity"] >= before

    reloaded = client.get(f"/api/analyses/{analysis['id']}").json()
    assert by_code(reloaded)["TF-06"]["current_maturity"] == changed["current_maturity"]


def test_progress_is_clamped_to_target(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    response = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-14/progress",
        json={"delta": 5},
    )
    assert response.status_code == 200
    concept = by_code(response.json())["TF-14"]
    assert concept["current_maturity"] == concept["target_maturity"]
    assert concept["status"] == "skip"
    assert concept["progress"] == 1


def test_unknown_background_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/profiles",
        json={
            "goal_id": "aws-foundations",
            "goal_title": "Goal",
            "stack_id": "cobol",
            "skills": [],
        },
    )
    assert response.status_code == 422
    assert "cobol" in response.json()["detail"]


def test_agent_falls_back_to_curated_bridge(client: TestClient) -> None:
    response = client.post(
        "/api/agent/explain",
        json={"concept_code": "TF-09", "stack_id": "typescript", "notes": ""},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] in {"llm", "fallback"}
    assert body["idea"]
    assert body["quiz"]["options"][body["quiz"]["answer"]]


def test_openapi_lists_new_capabilities(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    assert "/api/stacks" in spec["paths"]
    assert "/api/concepts/{concept_code}/bridge" in spec["paths"]
    assert "/api/analyses/{analysis_id}/concepts/{concept_code}/progress" in spec["paths"]
    assert "/api/agent/explain" in spec["paths"]
