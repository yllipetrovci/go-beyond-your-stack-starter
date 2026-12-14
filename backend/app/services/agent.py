"""The agent layer: personalize a bridge and generate a check.

The curated bridge bank is the source of truth and the deterministic fallback.
When an OpenAI-compatible provider is configured, the agent adds a personalized
sentence and a freshly written quiz. Any failure (no key, timeout, bad JSON,
unknown concept) returns the curated version and sets mode="fallback", so the
learning flow never breaks.
"""

import hashlib
import json
import urllib.error
import urllib.request

from app.config import Settings, get_settings
from app.models.agent import AgentBridgeOut, AgentQuizOut, AgentTracksOut, QuizOut, TrackPlanOut
from app.models.concept import Anchor, Bridge
from app.services import concepts

SYSTEM_PROMPT = (
    "You teach Terraform by analogy to the learner's existing background. "
    "Return ONLY a JSON object with keys: idea (string), personalized (string, "
    "one or two sentences addressed to the learner), boundary (string, where the "
    "analogy breaks), quiz (object with question, options (4 strings), answer "
    "(0-based index), explanation). Stay accurate and never invent Terraform "
    "features."
)


def explain(
    concept_code: str,
    stack_id: str,
    notes: str = "",
    settings: Settings | None = None,
) -> AgentBridgeOut:
    resolved = settings or get_settings()
    bridge = concepts.get_bridge(concept_code)
    if bridge is None:
        raise concepts.ConceptError(f"Unknown concept: {concept_code}")

    anchor = bridge.anchors.get(stack_id)
    fallback_quiz = deterministic_quiz(bridge)
    fallback = _bridge_out(bridge, anchor, fallback_quiz)

    if not resolved.llm_configured:
        return fallback

    try:
        payload = _call_llm(bridge, anchor, stack_id, notes, resolved)
        quiz = QuizOut.model_validate(payload["quiz"])
        return AgentBridgeOut(
            mode="llm",
            concept_code=bridge.code,
            idea=str(payload.get("idea") or bridge.idea),
            anchor_label=anchor.label if anchor else None,
            anchor_snippet=anchor.snippet if anchor else None,
            anchor_note=anchor.note if anchor else None,
            boundary=str(payload.get("boundary") or bridge.boundary),
            personalized=str(payload.get("personalized") or ""),
            quiz=quiz,
        )
    except Exception as exc:  # noqa: BLE001 - any agent failure must degrade gracefully
        fallback.error = _short_error(exc)
        return fallback


def quiz(concept_code: str, stack_id: str, settings: Settings | None = None) -> AgentQuizOut:
    resolved = settings or get_settings()
    bridge = concepts.get_bridge(concept_code)
    if bridge is None:
        raise concepts.ConceptError(f"Unknown concept: {concept_code}")

    if not resolved.llm_configured:
        return AgentQuizOut(mode="fallback", quiz=deterministic_quiz(bridge))

    try:
        payload = _call_llm(bridge, bridge.anchors.get(stack_id), stack_id, "", resolved)
        return AgentQuizOut(mode="llm", quiz=QuizOut.model_validate(payload["quiz"]))
    except Exception as exc:  # noqa: BLE001
        return AgentQuizOut(
            mode="fallback",
            quiz=deterministic_quiz(bridge),
            error=_short_error(exc),
        )


def deterministic_quiz(bridge: Bridge) -> QuizOut:
    """A stable multiple-choice check built from the curated bridge bank."""
    others = [item for item in concepts.load_bridges() if item.code != bridge.code]
    seed = int(hashlib.sha256(bridge.code.encode()).hexdigest(), 16)
    distractors = [
        others[(seed + offset) % len(others)].idea for offset in (0, 1)
    ]
    options = [bridge.idea, *distractors]
    rotation = seed % len(options)
    options = options[rotation:] + options[:rotation]
    answer = options.index(bridge.idea)
    return QuizOut(
        question=f"Which idea belongs to “{bridge.code}”?",
        options=options,
        answer=answer,
        explanation=bridge.boundary,
    )


# Mocked goal → track plans. A real LLM will generate these dynamically:
# call it here (same provider/adapter as _call_llm), validate with TrackPlanOut,
# and keep this table as the mode="fallback" path when the provider is down.
MOCK_TRACK_PLANS: dict[str, list[tuple[str, str]]] = {
    "aws-foundations": [
        ("foundations", "Everything else builds on the language and workflow."),
        ("security", "Your first real resources must be safe by default."),
        ("scale", "Then grow: networking, regions and reuse."),
        ("cost", "Finish with the lifecycle that controls the bill."),
    ],
    "interview": [
        ("foundations", "Interviewers probe the core loop first — nail this."),
        ("security", "Least-privilege scenarios come up in almost every loop."),
        ("cost", "Plan / apply / destroy questions are interview classics."),
        ("scale", "Round it out with networking and reuse at scale."),
    ],
    "migrate": [
        ("foundations", "Read the code you are about to write, first."),
        ("cost", "State and the apply loop come first when code-ifying clicks."),
        ("security", "Rebuild the console setup with safe defaults."),
        ("scale", "Then grow it: networking, regions and reuse."),
    ],
}

MOCK_TRACK_DEFAULT: list[tuple[str, str]] = [
    ("foundations", "Start where everything connects."),
    ("security", "Make your first resources safe by default."),
    ("scale", "Then grow: networking, regions and reuse."),
    ("cost", "Finish with the lifecycle that controls the bill."),
]


def tracks(
    goal_id: str,
    goal_title: str = "",
    stack_id: str = "typescript",
    notes: str = "",
    settings: Settings | None = None,
) -> AgentTracksOut:
    """Order the four tracks for a goal. Mocked for now (mode="fallback").

    When the LLM is wired up, send {goal, stack, notes, track summaries} to the
    provider here, validate the ordered tracks with TrackPlanOut, and return
    mode="llm". The mock below stays as the graceful fallback.
    """
    _ = (goal_title, stack_id, notes, settings)  # reserved for the LLM prompt
    plan = MOCK_TRACK_PLANS.get(goal_id, MOCK_TRACK_DEFAULT)
    return AgentTracksOut(
        mode="fallback",
        goal_id=goal_id,
        tracks=[
            TrackPlanOut(track=track, priority=index, reason=reason)
            for index, (track, reason) in enumerate(plan, start=1)
        ],
    )


def _bridge_out(bridge: Bridge, anchor: Anchor | None, quiz_item: QuizOut) -> AgentBridgeOut:
    return AgentBridgeOut(
        mode="fallback",
        concept_code=bridge.code,
        idea=bridge.idea,
        anchor_label=anchor.label if anchor else None,
        anchor_snippet=anchor.snippet if anchor else None,
        anchor_note=anchor.note if anchor else None,
        boundary=bridge.boundary,
        personalized="",
        quiz=quiz_item,
    )


def _call_llm(
    bridge: Bridge,
    anchor: Anchor | None,
    stack_id: str,
    notes: str,
    settings: Settings,
) -> dict[str, object]:
    user_payload = {
        "concept": bridge.code,
        "idea": bridge.idea,
        "boundary": bridge.boundary,
        "background": stack_id,
        "anchor": anchor.model_dump() if anchor else None,
        "learner_notes": notes,
    }
    body = json.dumps(
        {
            "model": settings.llm_model,
            "temperature": settings.llm_temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(user_payload)},
            ],
        }
    ).encode("utf-8")

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.llm_api_key.get_secret_value()}",
            "User-Agent": "bridgeform/0.1",
            "x-opencode-session": "bridgeform-demo",
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=settings.llm_timeout_seconds) as response:
        raw = json.loads(response.read().decode("utf-8"))

    content = raw["choices"][0]["message"]["content"]
    return _parse_json(content)


def _parse_json(content: str) -> dict[str, object]:
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("Agent did not return a JSON object")
    return parsed


def _short_error(exc: Exception) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        return f"Provider returned HTTP {exc.code}"
    if isinstance(exc, urllib.error.URLError):
        return "Provider unreachable"
    return f"{type(exc).__name__}: {exc}"[:200]
