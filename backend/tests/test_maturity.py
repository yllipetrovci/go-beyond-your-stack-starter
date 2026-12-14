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


def pass_check(client: TestClient, analysis_id: int, code: str) -> tuple[str, int]:
    """Create a lesson check and find the option the server marks correct."""
    check = client.post(f"/api/analyses/{analysis_id}/concepts/{code}/check")
    assert check.status_code == 201, check.text
    check_body = check.json()
    url = f"/api/analyses/{analysis_id}/concepts/{code}/check/{check_body['id']}/answer"
    for index in range(len(check_body["options"])):
        answer = client.post(url, json={"answer_index": index})
        assert answer.status_code == 200, answer.text
        if answer.json()["correct"]:
            return check_body["id"], index
    raise AssertionError("the check has no correct option")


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
    check_id, answer = pass_check(client, analysis["id"], "TF-06")

    response = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-06/progress",
        json={"delta": 1, "check_id": check_id, "answer_index": answer},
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


def test_progress_requires_a_passed_check(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    before = by_code(analysis)["TF-06"]["current_maturity"]

    missing = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-06/progress",
        json={"delta": 1},
    )
    assert missing.status_code == 422
    assert "check" in missing.json()["detail"].lower()

    check_id, answer = pass_check(client, analysis["id"], "TF-06")
    wrong = (answer + 1) % 4
    failed = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-06/progress",
        json={"delta": 1, "check_id": check_id, "answer_index": wrong},
    )
    assert failed.status_code == 422
    assert "correct" in failed.json()["detail"].lower()

    after = by_code(client.get(f"/api/analyses/{analysis['id']}").json())["TF-06"]
    assert after["current_maturity"] == before


def test_progress_is_clamped_to_target(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    check_id, answer = pass_check(client, analysis["id"], "TF-14")
    response = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-14/progress",
        json={"delta": 5, "check_id": check_id, "answer_index": answer},
    )
    assert response.status_code == 200
    concept = by_code(response.json())["TF-14"]
    assert concept["current_maturity"] == concept["target_maturity"]
    assert concept["status"] == "skip"
    assert concept["progress"] == 1


def test_rewind_needs_no_check(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    check_id, answer = pass_check(client, analysis["id"], "TF-02")
    advanced = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-02/progress",
        json={"delta": 1, "check_id": check_id, "answer_index": answer},
    ).json()
    moved = by_code(advanced)["TF-02"]["current_maturity"]

    rewound = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-02/progress",
        json={"delta": -1},
    )
    assert rewound.status_code == 200
    assert by_code(rewound.json())["TF-02"]["current_maturity"] < moved


def test_check_answer_endpoint_rejects_unknown_check(client: TestClient) -> None:
    analysis = create_analysis(client, create_profile(client))
    response = client.post(
        f"/api/analyses/{analysis['id']}/concepts/TF-06/check/nope/answer",
        json={"answer_index": 0},
    )
    assert response.status_code == 404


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


def test_agent_tracks_orders_tracks_per_goal(client: TestClient) -> None:
    for goal_id in ["aws-foundations", "interview", "migrate", "custom", "something-unknown"]:
        response = client.post(
            "/api/agent/tracks",
            json={"goal_id": goal_id, "goal_title": "Whatever", "stack_id": "typescript"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["mode"] == "fallback"  # mocked until the LLM is wired up
        ordered = [item["track"] for item in sorted(body["tracks"], key=lambda t: t["priority"])]
        assert sorted(ordered) == ["cost", "foundations", "scale", "security"]
        assert ordered[0] == "foundations"
        assert all(item["reason"] for item in body["tracks"])


def test_agent_tracks_reorders_for_interview_and_migrate(client: TestClient) -> None:
    interview = client.post(
        "/api/agent/tracks",
        json={"goal_id": "interview", "stack_id": "typescript"},
    ).json()
    migrate = client.post(
        "/api/agent/tracks",
        json={"goal_id": "migrate", "stack_id": "typescript"},
    ).json()
    def by_priority(body: dict) -> list[str]:
        return [t["track"] for t in sorted(body["tracks"], key=lambda t: t["priority"])]

    assert by_priority(interview).index("cost") < by_priority(interview).index("scale")
    assert by_priority(migrate).index("cost") < by_priority(migrate).index("security")


def test_agent_tracks_rejects_unknown_stack(client: TestClient) -> None:
    response = client.post(
        "/api/agent/tracks",
        json={"goal_id": "interview", "stack_id": "cobol"},
    )
    assert response.status_code == 422


def test_openapi_lists_new_capabilities(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    assert "/api/stacks" in spec["paths"]
    assert "/api/concepts/{concept_code}/bridge" in spec["paths"]
    assert "/api/analyses/{analysis_id}/concepts/{concept_code}/progress" in spec["paths"]
    assert "/api/analyses/{analysis_id}/concepts/{concept_code}/check" in spec["paths"]
    assert "/api/agent/explain" in spec["paths"]
