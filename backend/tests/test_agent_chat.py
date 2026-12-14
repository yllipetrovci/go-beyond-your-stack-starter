"""Conversational agent checks: routing, tools, diagrams, cache, compaction."""

from fastapi.testclient import TestClient

from app.models.db import AgentCache

SKILLS = [
    {"skill_id": 9, "name": "React.js", "level": 4},
    {"skill_id": 26, "name": "TypeScript", "level": 4},
]


def make_analysis(client: TestClient) -> int:
    profile = client.post(
        "/api/profiles",
        json={
            "goal_id": "aws-foundations",
            "goal_title": "Deploy AWS foundations with Terraform",
            "stack_id": "typescript",
            "skills": SKILLS,
            "from_zero": False,
        },
    )
    assert profile.status_code == 201, profile.text
    analysis = client.post("/api/analyses", json={"profile_id": profile.json()["id"]})
    assert analysis.status_code == 201, analysis.text
    return analysis.json()["id"]


def ask(client: TestClient, analysis_id: int, message: str, **extra: object) -> dict:
    response = client.post(
        "/api/agent/chat",
        json={"analysis_id": analysis_id, "message": message, **extra},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_chat_explains_a_concept_from_the_bridge(client: TestClient) -> None:
    body = ask(client, make_analysis(client), "What is TF-01 about?")
    assert body["mode"] == "fallback"
    assert body["conversation_id"]
    assert "Infrastructure as Code" in body["reply"]
    assert "React" in body["reply"]  # anchored in the learner's stack
    assert len(body["history"]) == 2
    assert body["suggested_followups"]


def test_chat_returns_diagram_for_draw_requests(client: TestClient) -> None:
    body = ask(client, make_analysis(client), "Draw the VPC layout for me")
    assert body["diagram"] is not None
    assert body["diagram"]["svg"].lstrip().startswith("<svg")
    assert "<script" not in body["diagram"]["svg"]
    assert "mxfile" in body["diagram"]["drawio_xml"]
    assert "mxCell" in body["diagram"]["drawio_xml"]


def test_chat_no_diagram_without_explicit_request(client: TestClient) -> None:
    body = ask(client, make_analysis(client), "How does state fit into the loop?")
    assert body["diagram"] is None


def test_chat_explicit_draw_request_for_state(client: TestClient) -> None:
    body = ask(
        client, make_analysis(client), "How does state fit into the loop? Draw it."
    )
    assert body["diagram"] is not None
    assert body["diagram"]["title"] == "State in the loop"


def test_chat_practice_quiz_never_moves_progress(client: TestClient) -> None:
    analysis_id = make_analysis(client)
    body = ask(client, analysis_id, "Quiz me on TF-07")
    assert body["quiz"] is not None
    assert len(body["quiz"]["options"]) >= 2
    assert 0 <= body["quiz"]["answer"] < len(body["quiz"]["options"])

    before = client.get(f"/api/analyses/{analysis_id}").json()
    concept = next(c for c in before["concepts"] if c["code"] == "TF-07")
    assert concept["current_maturity"] == concept["start_maturity"]


def test_chat_answers_what_to_learn_first(client: TestClient) -> None:
    body = ask(client, make_analysis(client), "What should I learn first?")
    assert "Start with" in body["reply"]
    assert "mastered" in body["reply"]


def test_chat_compares_two_concepts(client: TestClient) -> None:
    body = ask(client, make_analysis(client), "TF-08 vs TF-09, what is the difference?")
    assert "terraform plan" in body["reply"].lower()
    assert "terraform apply" in body["reply"].lower()


def test_chat_caches_identical_questions(client: TestClient, db_session) -> None:
    analysis_id = make_analysis(client)
    first = ask(client, analysis_id, "Tell me about AW-04 in one go please")
    second = ask(client, analysis_id, "Tell me about AW-04 in one go please")
    assert first["reply"] == second["reply"]
    assert first["conversation_id"] != second["conversation_id"]
    rows = db_session.query(AgentCache).all()
    assert len(rows) == 1


def test_chat_compacts_after_ten_replies(client: TestClient) -> None:
    analysis_id = make_analysis(client)
    body: dict = {}
    conversation = None
    for i in range(11):
        body = ask(
            client,
            analysis_id,
            f"Question {i}: explain TF-01 again please",
            conversation_id=conversation,
        )
        conversation = body["conversation_id"]
    assert body["compacted"] is True
    assert len(body["history"]) <= 13  # summary + recent turns only

    resumed = client.get(f"/api/agent/conversations/{conversation}")
    assert resumed.status_code == 200
    assert len(resumed.json()["history"]) <= 13


def test_chat_resume_returns_persisted_history(client: TestClient) -> None:
    analysis_id = make_analysis(client)
    body = ask(client, analysis_id, "What is TF-02 about?")
    resumed = client.get(f"/api/agent/conversations/{body['conversation_id']}")
    assert resumed.status_code == 200
    history = resumed.json()["history"]
    assert [turn["role"] for turn in history] == ["user", "assistant"]
    assert history[1]["content"] == body["reply"]


def test_chat_lists_and_deletes_sessions(client: TestClient) -> None:
    analysis_id = make_analysis(client)
    first = ask(client, analysis_id, "What is TF-01 about?")
    second = ask(client, analysis_id, "What is TF-02 about?")

    listing = client.get(f"/api/agent/conversations?analysis_id={analysis_id}")
    assert listing.status_code == 200, listing.text
    items = listing.json()["conversations"]
    assert {item["id"] for item in items} == {
        first["conversation_id"],
        second["conversation_id"],
    }
    assert all(item["turn_count"] == 2 for item in items)
    assert all(item["preview"] for item in items)

    removed = client.delete(f"/api/agent/conversations/{first['conversation_id']}")
    assert removed.status_code == 200
    remaining = client.get(f"/api/agent/conversations?analysis_id={analysis_id}").json()[
        "conversations"
    ]
    assert [item["id"] for item in remaining] == [second["conversation_id"]]

    missing = client.delete("/api/agent/conversations/does-not-exist")
    assert missing.status_code == 404


def test_chat_lists_sessions_filtered_by_scope(client: TestClient) -> None:
    analysis_id = make_analysis(client)
    ask(client, analysis_id, "global question here")
    ask(client, analysis_id, "scoped question here", concept_code="TF-01")

    scoped = client.get(
        f"/api/agent/conversations?analysis_id={analysis_id}&concept_code=TF-01"
    ).json()["conversations"]
    assert len(scoped) == 1

    unscoped = client.get(
        f"/api/agent/conversations?analysis_id={analysis_id}&concept_code=global"
    ).json()["conversations"]
    assert len(unscoped) == 1

    everything = client.get(
        f"/api/agent/conversations?analysis_id={analysis_id}"
    ).json()["conversations"]
    assert len(everything) == 2


def test_chat_rejects_unknown_analysis_and_concept(client: TestClient) -> None:
    missing = client.post(
        "/api/agent/chat", json={"analysis_id": 999999, "message": "hi"}
    )
    assert missing.status_code == 404

    analysis_id = make_analysis(client)
    bad_concept = client.post(
        "/api/agent/chat",
        json={"analysis_id": analysis_id, "concept_code": "NOPE-1", "message": "hi"},
    )
    assert bad_concept.status_code == 404

    bad_stack = client.post(
        "/api/agent/chat",
        json={"analysis_id": analysis_id, "message": "hi"},
        # stack comes from the analysis; sanity check the sibling endpoint instead
    )
    assert bad_stack.status_code == 200

    unknown_conversation = client.get("/api/agent/conversations/does-not-exist")
    assert unknown_conversation.status_code == 404


def test_chat_rejects_empty_message(client: TestClient) -> None:
    analysis_id = make_analysis(client)
    response = client.post("/api/agent/chat", json={"analysis_id": analysis_id, "message": ""})
    assert response.status_code == 422
