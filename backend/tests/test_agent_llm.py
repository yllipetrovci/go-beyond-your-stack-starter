"""LLM-path checks with a stubbed provider: no key, no spend, no network.

These prove the tool loop, router classification and LLM compaction work once a
real key is configured. Live verification still needs `LLM_API_KEY` set.
"""

import json

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.services import agent as agent_service
from app.services import agent_chat


def fake_settings(**overrides: object) -> Settings:
    return Settings(
        llm_api_key="test-key",
        llm_base_url="https://example.test/v1",
        llm_model="test-model",
        llm_timeout_seconds=1.0,
        **overrides,  # type: ignore[arg-type]
    )


class FakeResponse:
    def __init__(self, payload: dict):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def read(self) -> bytes:
        return json.dumps(self._payload).encode()


def scripted_urlopen(responses: list[dict]):
    calls: list[dict] = []

    def fake(request: object, timeout: object = None) -> FakeResponse:
        assert responses, "stubbed provider ran out of scripted responses"
        return FakeResponse(responses.pop(0))

    fake.calls = calls  # type: ignore[attr-defined]
    return fake


def make_analysis(client: TestClient) -> int:
    profile = client.post(
        "/api/profiles",
        json={
            "goal_id": "aws-foundations",
            "goal_title": "Deploy",
            "stack_id": "typescript",
            "skills": [{"skill_id": 9, "name": "React.js", "level": 4}],
            "from_zero": False,
        },
    )
    assert profile.status_code == 201, profile.text
    analysis = client.post("/api/analyses", json={"profile_id": profile.json()["id"]})
    assert analysis.status_code == 201, analysis.text
    return analysis.json()["id"]


def tool_call(name: str, args: dict, call_id: str = "call_1") -> dict:
    return {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": call_id,
                            "type": "function",
                            "function": {"name": name, "arguments": json.dumps(args)},
                        }
                    ],
                }
            }
        ]
    }


def text_reply(text: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": text}}]}


def intent_reply(intent: str, wants_diagram: bool = False) -> dict:
    return text_reply(json.dumps({"intent": intent, "wants_diagram": wants_diagram}))


def test_chat_tool_loop_calls_generate_diagram(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        agent_chat, "get_settings", lambda: fake_settings()
    )
    # 1st call classifies intent, 2nd issues the tool call, 3rd writes the reply.
    monkeypatch.setattr(
        "urllib.request.urlopen",
        scripted_urlopen(
            [
                intent_reply("diagram", True),
                tool_call("generate_diagram", {"spec": "vpc"}),
                text_reply("Here is your VPC layout."),
            ]
        ),
    )
    analysis_id = make_analysis(client)
    response = client.post(
        "/api/agent/chat",
        json={"analysis_id": analysis_id, "message": "show me the network"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == "llm"
    assert body["diagram"] is not None
    assert body["diagram"]["title"] == "VPC layout"
    assert "mxfile" in body["diagram"]["drawio_xml"]
    assert "VPC layout" in body["reply"]


def test_chat_llm_router_classifies_quiz_intent(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(agent_chat, "get_settings", lambda: fake_settings())
    monkeypatch.setattr(
        agent_chat,
        "_llm_json",
        lambda messages, resolved: {"intent": "quiz", "wants_diagram": False},
    )
    analysis_id = make_analysis(client)
    response = client.post(
        "/api/agent/chat",
        json={"analysis_id": analysis_id, "message": "totally ambiguous words here"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["quiz"] is not None


def test_chat_compaction_summary_uses_llm_when_configured(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(agent_chat, "get_settings", lambda: fake_settings())
    monkeypatch.setattr(
        agent_chat, "_llm_text", lambda messages, resolved: "Mock compacted summary."
    )
    analysis_id = make_analysis(client)
    conversation = None
    body: dict = {}
    for i in range(11):
        response = client.post(
            "/api/agent/chat",
            json={
                "analysis_id": analysis_id,
                "message": f"hello again {i} TF-01",
                "conversation_id": conversation,
            },
        )
        assert response.status_code == 200, response.text
        body = response.json()
        conversation = body["conversation_id"]
    assert body["compacted"] is True
    assert len(body["history"]) <= 13


def test_explain_uses_llm_when_configured(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(agent_service, "get_settings", lambda: fake_settings())
    quiz = {
        "question": "Q?",
        "options": ["A", "B"],
        "answer": 0,
        "explanation": "Because.",
    }
    monkeypatch.setattr(
        agent_service,
        "_call_llm",
        lambda *args, **kwargs: {
            "idea": "Custom idea",
            "personalized": "Written just for you.",
            "boundary": "Custom boundary",
            "quiz": quiz,
        },
    )
    response = client.post(
        "/api/agent/explain",
        json={"concept_code": "TF-01", "stack_id": "typescript", "notes": ""},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == "llm"
    assert body["personalized"] == "Written just for you."


def test_temperature_setting_reaches_provider_payload(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        agent_service, "get_settings", lambda: fake_settings(llm_temperature=1.0)
    )
    seen: dict = {}

    class SpyResponse(FakeResponse):
        pass

    def fake(request: object, timeout: object = None) -> FakeResponse:
        seen.update(json.loads(request.data))  # type: ignore[union-attr]
        return FakeResponse(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(
                                {
                                    "idea": "I",
                                    "personalized": "P",
                                    "boundary": "B",
                                    "quiz": {
                                        "question": "Q?",
                                        "options": ["A", "B"],
                                        "answer": 0,
                                        "explanation": "E",
                                    },
                                }
                            ),
                        }
                    }
                ]
            }
        )

    monkeypatch.setattr("urllib.request.urlopen", fake)
    response = client.post(
        "/api/agent/explain",
        json={"concept_code": "TF-01", "stack_id": "typescript", "notes": ""},
    )
    assert response.status_code == 200, response.text
    assert seen.get("temperature") == 1.0
    assert response.json()["mode"] == "llm"
