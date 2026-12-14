"""Conversational learning agent: route → tools → respond, with cache + compaction.

Pipeline (each stage is independently testable):
  1. router      — intent + topic from the message (LLM JSON when configured,
                   keyword rules as the deterministic fallback)
  2. tools       — explain_concept, compare_concepts, learning_status,
                   make_quiz, generate_diagram (server-side, like tool calling)
  3. responder   — composes the reply from tool output (LLM with a tool loop
                   when configured, curated templates as fallback)
  4. compaction  — after 10 assistant replies, oldest turns fold into a summary

Diagrams are rendered twice from one layout spec: SVG for the chat preview
(sanitized, no scripts) and draw.io mxfile XML for editable download.
"""

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from xml.sax.saxutils import escape as xml_escape

from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models.agent import (
    AgentChatOut,
    ChatDiagramOut,
    ChatQuizOut,
    ChatTurnOut,
)
from app.models.db import AgentCache, AgentConversation, Analysis, ConceptScore, utcnow
from app.services import agent as agent_service
from app.services import concepts
from app.services.agent import deterministic_quiz

COMPACT_AFTER_ASSISTANT_TURNS = 10
KEEP_RECENT_TURNS = 12
# Bump when the renderer, templates or copy change so stale cached
# answers are never served after a deploy.
CACHE_VERSION = "v3"


class AnalysisNotFound(LookupError):
    """Raised when a chat references an unknown analysis."""


class ConceptNotFound(LookupError):
    """Raised when a chat references a concept outside the catalog."""


@dataclass(frozen=True)
class Route:
    intent: str  # explain | compare | plan | quiz | diagram
    concept_code: str | None
    other_code: str | None
    wants_diagram: bool
    diagram_spec: str | None


def get_conversation(db: Session, conversation_id: str) -> AgentConversation | None:
    return db.get(AgentConversation, conversation_id)


def list_conversations(
    db: Session,
    analysis_id: int,
    concept_code: str | None = None,
) -> list[AgentConversation]:
    """All sessions for an analysis, newest first. `concept_code="global"`
    selects only unscoped (global assistant) sessions."""
    query = (
        db.query(AgentConversation)
        .filter(AgentConversation.analysis_id == analysis_id)
        .order_by(AgentConversation.updated_at.desc())
    )
    if concept_code is not None:
        if concept_code == "global":
            query = query.filter(AgentConversation.concept_code.is_(None))
        else:
            query = query.filter(AgentConversation.concept_code == concept_code)
    return list(query.all())


def delete_conversation(db: Session, conversation_id: str) -> bool:
    conversation = db.get(AgentConversation, conversation_id)
    if conversation is None:
        return False
    db.delete(conversation)
    db.commit()
    return True


def conversation_summary(conversation: AgentConversation) -> dict:
    turns = [t for t in conversation.turns if isinstance(t, dict)]
    preview = next(
        (str(t.get("content", ""))[:80] for t in turns if t.get("role") == "user"),
        "",
    )
    return {
        "id": conversation.id,
        "analysis_id": conversation.analysis_id,
        "concept_code": conversation.concept_code,
        "preview": preview,
        "turn_count": len(turns),
        "updated_at": conversation.updated_at,
    }


def chat(
    db: Session,
    analysis_id: int,
    message: str,
    concept_code: str | None = None,
    conversation_id: str | None = None,
    settings: Settings | None = None,
) -> AgentChatOut:
    """One conversational turn: load history, answer, persist, maybe compact."""
    resolved = settings or get_settings()
    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise AnalysisNotFound(analysis_id)
    if concept_code is not None and concepts.concept_index().get(concept_code) is None:
        raise ConceptNotFound(concept_code)

    conversation = _load_or_create(db, analysis_id, concept_code, conversation_id)
    stack = concepts.get_stack(analysis.stack_id)
    stack_id = stack.id if stack else concepts.default_stack_id()
    stack_label = stack.label if stack else stack_id

    route = _route(message, concept_code or conversation.concept_code, resolved)

    cache_key = _cache_key(stack_id, route, message, db, analysis_id)
    cached = _cache_get(db, cache_key) if cache_key else None
    if cached is not None:
        payload = cached
        mode = payload.get("mode", "fallback")
    else:
        payload, mode = _respond(db, analysis, stack_id, stack_label, route, message, resolved)
        if cache_key:
            _cache_put(db, cache_key, {**payload, "mode": mode})

    turns = _append_turn(db, conversation, message, payload)
    compacted = _maybe_compact(db, conversation, resolved)
    if compacted:
        turns = [dict(turn) for turn in conversation.turns if isinstance(turn, dict)]

    history = [
        ChatTurnOut(
            role=turn["role"],  # type: ignore[typeddict-item]
            content=str(turn["content"]),
            diagram=diagram_out(turn.get("diagram")),
            quiz=quiz_out(turn.get("quiz")),
        )
        for turn in turns
    ]
    return AgentChatOut(
        mode=mode,  # type: ignore[arg-type]
        conversation_id=conversation.id,
        reply=str(payload["reply"]),
        diagram=diagram_out(payload.get("diagram")),
        quiz=quiz_out(payload.get("quiz")),
        suggested_followups=[str(item) for item in payload.get("followups", [])],
        compacted=compacted,
        history=history,
    )


# ---------------------------------------------------------------------------
# Conversation persistence + compaction
# ---------------------------------------------------------------------------


def _load_or_create(
    db: Session,
    analysis_id: int,
    concept_code: str | None,
    conversation_id: str | None,
) -> AgentConversation:
    if conversation_id:
        existing = db.get(AgentConversation, conversation_id)
        if existing is not None and existing.analysis_id == analysis_id:
            if concept_code:
                existing.concept_code = concept_code
            return existing
    conversation = AgentConversation(analysis_id=analysis_id, concept_code=concept_code)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def _append_turn(
    db: Session, conversation: AgentConversation, message: str, payload: dict
) -> list[dict]:
    turns: list[dict] = list(conversation.turns)
    turns.append({"role": "user", "content": message})
    turns.append(
        {
            "role": "assistant",
            "content": payload["reply"],
            "diagram": payload.get("diagram"),
            "quiz": payload.get("quiz"),
        }
    )
    conversation.turns_json = json.dumps(turns)
    conversation.updated_at = utcnow()
    db.commit()
    db.refresh(conversation)
    return list(conversation.turns)


def _maybe_compact(db: Session, conversation: AgentConversation, resolved: Settings) -> bool:
    turns: list[dict] = list(conversation.turns)
    assistant_count = sum(1 for turn in turns if turn.get("role") == "assistant")
    if assistant_count <= COMPACT_AFTER_ASSISTANT_TURNS:
        return False

    keep = turns[-KEEP_RECENT_TURNS:] if len(turns) > KEEP_RECENT_TURNS else turns
    dropped = turns[: len(turns) - len(keep)]
    summary_addition = _summarize(dropped, resolved)
    combined = (
        f"{conversation.summary}\n{summary_addition}".strip()
        if conversation.summary
        else summary_addition
    )
    conversation.summary = combined
    conversation.turns_json = json.dumps(keep)
    conversation.updated_at = utcnow()
    db.commit()
    db.refresh(conversation)
    return True


def _summarize(dropped: list[dict], resolved: Settings) -> str:
    """Fold old turns into memory. LLM when available, extractive otherwise."""
    texts = [str(turn.get("content", "")) for turn in dropped if turn.get("content")]
    if resolved.llm_configured and texts:
        try:
            content = _llm_text(
                [
                    {
                        "role": "system",
                        "content": "Summarize this tutoring exchange in 3 short bullets: "
                        "learner goal, concepts discussed, what clicked or confused. "
                        "Plain text, no preamble.",
                    },
                    {"role": "user", "content": "\n".join(texts)[:3000]},
                ],
                resolved,
            )
            if content.strip():
                return content.strip()
        except Exception:  # noqa: BLE001 — summarization must never break chat
            pass
    discussed = sorted(
        {code for text in texts for code in _mentioned_codes(" ".join(texts))}
    )
    first_q = next((text for text in texts), "")
    parts = [f"Earlier asked: {first_q[:140]}"]
    if discussed:
        parts.append(f"Concepts covered: {', '.join(discussed)}")
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Exact-match cache (key already contains a data hash, so edits invalidate)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _data_version() -> str:
    settings = get_settings()
    digest = hashlib.sha256()
    for path in (settings.concepts_path, settings.bridges_path):
        try:
            digest.update(path.read_bytes())
        except OSError:
            digest.update(path.as_posix().encode())
    return digest.hexdigest()[:16]


def _progress_fingerprint(db: Session, analysis_id: int) -> str:
    rows = (
        db.query(ConceptScore)
        .filter(ConceptScore.analysis_id == analysis_id)
        .order_by(ConceptScore.position)
        .all()
    )
    digest = hashlib.sha256()
    for row in rows:
        digest.update(f"{row.concept_code}:{round(row.current_maturity, 2)}".encode())
    return digest.hexdigest()[:16]


def _cache_key(
    stack_id: str, route: Route, message: str, db: Session, analysis_id: int
) -> str | None:
    if route.intent == "plan":
        # Learning status changes with progress; fingerprint it so the cache
        # stays correct without any purge job.
        fingerprint = _progress_fingerprint(db, analysis_id)
    else:
        fingerprint = "static"
    normalized = " ".join(message.strip().lower().split())
    raw = "|".join(
        [
            CACHE_VERSION,
            _data_version(),
            stack_id,
            route.intent,
            route.concept_code or "",
            route.other_code or "",
            route.diagram_spec or "",
            fingerprint,
            normalized,
        ]
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def _cache_get(db: Session, key: str) -> dict | None:
    row = db.get(AgentCache, key)
    if row is None:
        return None
    try:
        value = row.value
        return value if isinstance(value, dict) else None
    except (ValueError, TypeError):
        return None


def _cache_put(db: Session, key: str, payload: dict) -> None:
    db.merge(AgentCache(key=key, value_json=json.dumps(payload)))
    db.commit()


# ---------------------------------------------------------------------------
# Router: intent + topic (prompt-chaining step 1)
# ---------------------------------------------------------------------------

_DIAGRAM_TOPICS: list[tuple[str, tuple[str, ...]]] = [
    ("vpc", ("vpc", "subnet", "security group", "ec2")),
    ("lifecycle", ("lifecycle", "workflow", "init", "plan", "apply", "destroy")),
    ("iam", ("iam", "policy", "policies", "least privilege", "auth", "role")),
    ("state", ("state", "state file")),
]

_CODE_RE = r"\b([A-Z]{2,3}-\d{2})\b"


def _mentioned_codes(text: str) -> list[str]:
    import re

    catalog = set(concepts.concept_index())
    return [code for code in re.findall(_CODE_RE, text.upper()) if code in catalog]


def _route(message: str, scope_code: str | None, resolved: Settings) -> Route:
    lowered = message.lower()
    codes = _mentioned_codes(message)
    concept = codes[0] if codes else scope_code
    other = codes[1] if len(codes) > 1 else None

    wants_diagram = any(
        word in lowered
        for word in ("draw", "diagram", "visual", "chart", "map it", "show me how", "draw it")
    )
    spec = _topic_spec(lowered)

    if resolved.llm_configured:
        try:
            routed = _llm_route(message, concept, other, spec, wants_diagram, resolved)
            if routed is not None:
                return routed
        except Exception:  # noqa: BLE001 — router failure falls back to rules
            pass
    return _rule_route(lowered, concept, other, spec, wants_diagram)


def _topic_spec(lowered: str) -> str | None:
    for spec, keywords in _DIAGRAM_TOPICS:
        if any(keyword in lowered for keyword in keywords):
            return spec
    return None


def _rule_route(
    lowered: str, concept: str | None, other: str | None, spec: str | None, wants: bool
) -> Route:
    # Diagrams are explicit-only: no drawing unless the learner asked
    # with draw/diagram/visual/chart/map it/show me how/draw it.
    if any(word in lowered for word in ("quiz", "test me", "check me", "practice", "exam")):
        return Route("quiz", concept, None, wants, spec if wants else None)
    padded = f" {lowered} "
    if (
        " vs " in padded
        or "versus" in lowered
        or "difference between" in lowered
        or "compare" in lowered
    ):
        first, second = _compare_pair(lowered, concept, other)
        return Route("compare", first, second, wants, spec if wants else None)
    if any(
        phrase in lowered
        for phrase in (
            "what first",
            "where",
            "start",
            "what next",
            "order",
            "path",
            "should i learn",
            "roadmap",
            "plan",
        )
    ):
        return Route("plan", concept, None, wants, spec if wants else None)
    if wants:
        return Route("diagram", concept, None, True, spec or "lifecycle")
    return Route("explain", concept, None, False, None)


def _compare_pair(
    lowered: str, concept: str | None, other: str | None
) -> tuple[str | None, str | None]:
    if concept and other:
        return concept, other
    return concept, None


def _llm_route(
    message: str,
    concept: str | None,
    other: str | None,
    spec: str | None,
    wants: bool,
    resolved: Settings,
) -> Route | None:
    payload = _llm_json(
        [
            {
                "role": "system",
                "content": "Classify the learner message. Return ONLY JSON: "
                '{"intent": "explain|compare|plan|quiz|diagram", '
                '"wants_diagram": true|false}. '
                "diagram intent ONLY when the learner explicitly asks for a "
                "drawing (draw/diagram/visual/chart/map it/show me how/draw it). "
                "Structural how-questions without those words are explain.",
            },
            {"role": "user", "content": message[:1000]},
        ],
        resolved,
    )
    intent = str(payload.get("intent", "")).strip().lower()
    if intent not in {"explain", "compare", "plan", "quiz", "diagram"}:
        return None
    diagram = bool(payload.get("wants_diagram", False)) or wants
    if intent == "diagram" and not diagram:
        # LLM guessed a diagram without an explicit ask: answer in words.
        intent = "explain"
    return Route(intent, concept, other, diagram, spec if diagram else None)


# ---------------------------------------------------------------------------
# Tools (prompt-chaining step 2)
# ---------------------------------------------------------------------------


def _tool_explain(concept_code: str, stack_id: str) -> dict:
    bridge = concepts.get_bridge(concept_code)
    concept = concepts.concept_index().get(concept_code)
    anchor = concepts.anchor_for(concept_code, stack_id)
    return {
        "code": concept_code,
        "title": concept.title if concept else concept_code,
        "idea": bridge.idea if bridge else "",
        "boundary": bridge.boundary if bridge else "",
        "anchor_label": anchor[0] if anchor else None,
        "anchor_note": anchor[1] if anchor else None,
    }


def _tool_status(db: Session, analysis_id: int) -> dict:
    rows = (
        db.query(ConceptScore)
        .filter(ConceptScore.analysis_id == analysis_id)
        .order_by(ConceptScore.position)
        .all()
    )
    by_code = {row.concept_code: row for row in rows}
    done = {code for code, row in by_code.items() if _progress(row) >= 1}

    def available(row: ConceptScore) -> bool:
        return all(code in done for code in json.loads(row.prerequisites_json))

    upcoming = [row for row in rows if row.concept_code not in done and available(row)]
    in_progress = [row for row in rows if row.concept_code not in done and _progress(row) > 0]
    return {
        "done": len(done),
        "total": len(rows),
        "next": _row_title(upcoming[0]) if upcoming else None,
        "next_code": upcoming[0].concept_code if upcoming else None,
        "queue": [_row_title(row) for row in upcoming[1:4]],
        "in_progress": len(in_progress),
    }


def _progress(row: ConceptScore) -> float:
    if row.target_maturity <= row.start_maturity:
        return 1.0
    span = row.target_maturity - row.start_maturity
    return max(0.0, min(1.0, (row.current_maturity - row.start_maturity) / span))


def _row_title(row: ConceptScore) -> str:
    return f"{row.title} ({row.concept_code})"


def _tool_quiz(concept_code: str) -> dict:
    bridge = concepts.get_bridge(concept_code)
    if bridge is None:
        raise ConceptNotFound(concept_code)
    quiz = deterministic_quiz(bridge)
    return {
        "question": quiz.question,
        "options": quiz.options,
        "answer": quiz.answer,
        "explanation": quiz.explanation,
    }


# ---------------------------------------------------------------------------
# Diagrams: one layout spec renders as SVG + draw.io mxfile (step 2, tool 5)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _Node:
    id: str
    label: str
    sub: str
    x: int
    y: int
    w: int
    h: int
    fill: str = "#E3EDFE"
    stroke: str = "#1865F2"


@dataclass(frozen=True)
class _Edge:
    source: str
    target: str
    label: str = ""
    dashed: bool = False


@dataclass(frozen=True)
class _Diagram:
    title: str
    width: int
    height: int
    nodes: tuple[_Node, ...]
    edges: tuple[_Edge, ...]
    caption: str


def _diagram_spec(name: str, stack_label: str) -> _Diagram:
    if name == "vpc":
        return _Diagram(
            title="VPC layout",
            width=560,
            height=330,
            nodes=(
                _Node("vpc", "VPC", "your private network", 20, 20, 520, 280, "#F8FAFC", "#94A3B8"),
                _Node("suba", "Subnet A", "public", 45, 70, 220, 210),
                _Node("subb", "Subnet B", "private", 295, 70, 220, 210),
                _Node("ec2", "EC2", "your server", 80, 140, 150, 56, "#FFFFFF", "#1865F2"),
                _Node(
                    "sg", "Security group", "firewall rules",
                    80, 210, 150, 48, "#FEF3C7", "#D97706",
                ),
            ),
            edges=(
                _Edge("sg", "ec2", "allows 443"),
                _Edge("suba", "subb", "", True),
            ),
            caption="Traffic reaches EC2 through the security group.",
        )
    if name == "iam":
        return _Diagram(
            title="IAM basics",
            width=560,
            height=280,
            nodes=(
                _Node("acct", "AWS account", "who pays", 200, 20, 160, 52, "#F8FAFC", "#94A3B8"),
                _Node("users", "Users", "people", 60, 110, 140, 52),
                _Node("roles", "Roles", "workloads", 360, 110, 140, 52),
                _Node("pol", "Policy", "allowed actions", 200, 200, 160, 52, "#FEF3C7", "#D97706"),
            ),
            edges=(
                _Edge("acct", "users", ""),
                _Edge("acct", "roles", ""),
                _Edge("users", "pol", ""),
                _Edge("roles", "pol", ""),
            ),
            caption="Grant only the actions needed — least privilege.",
        )
    if name == "state":
        return _Diagram(
            title="State in the loop",
            width=560,
            height=220,
            nodes=(
                _Node("cfg", "Config", "desired", 20, 70, 110, 56, "#F8FAFC", "#94A3B8"),
                _Node("tf", "Terraform", "the tool", 150, 70, 120, 56),
                _Node("st", "State file", "memory", 290, 70, 110, 56, "#EDE9FE", "#7C3AED"),
                _Node("aws", "AWS", "reality", 420, 70, 120, 56, "#DCFCE7", "#16A34A"),
            ),
            edges=(
                _Edge("cfg", "tf", ""),
                _Edge("tf", "st", "writes"),
                _Edge("st", "aws", "compares"),
                _Edge("aws", "tf", "drift", True),
            ),
            caption="State is Terraform's memory of what exists.",
        )
    if name == "concept":
        return _Diagram(
            title="One idea, three angles",
            width=560,
            height=210,
            nodes=(
                _Node(
                    "anchor", (stack_label[:18] or "You"), "what you know",
                    20, 70, 150, 60, "#F8FAFC", "#94A3B8",
                ),
                _Node("idea", "Shared idea", "the bridge", 210, 60, 140, 80),
                _Node(
                    "bound", "Boundary", "where it breaks",
                    390, 70, 150, 60, "#FEF3C7", "#D97706",
                ),
            ),
            edges=(
                _Edge("anchor", "idea", "maps to"),
                _Edge("idea", "bound", "stops at"),
            ),
            caption="The bridge gets you moving; the boundary is what you must learn.",
        )
    # lifecycle (default): init → plan → apply, destroy dashed
    return _Diagram(
        title="The Terraform lifecycle",
        width=560,
        height=190,
        nodes=(
            _Node("init", "init", "fetch providers", 20, 55, 115, 56),
            _Node("plan", "plan", "preview the diff", 155, 55, 115, 56),
            _Node("apply", "apply", "money moves", 290, 55, 115, 56, "#DCFCE7", "#16A34A"),
            _Node("destroy", "destroy", "undo", 425, 55, 115, 56, "#F8FAFC", "#94A3B8"),
        ),
        edges=(
            _Edge("init", "plan", ""),
            _Edge("plan", "apply", ""),
            _Edge("apply", "destroy", "", True),
        ),
        caption="Money moves at apply. Destroy reverses it.",
    )


def _render_svg(diagram: _Diagram) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {diagram.width} {diagram.height}" '
        'role="img" font-family="Inter, system-ui, sans-serif">'
    ]
    by_id = {node.id: node for node in diagram.nodes}
    for edge in diagram.edges:
        source, target = by_id[edge.source], by_id[edge.target]
        x1, y1 = source.x + source.w, source.y + source.h // 2
        x2, y2 = target.x, target.y + target.h // 2
        dash = ' stroke-dasharray="5 4"' if edge.dashed else ""
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="#94A3B8" stroke-width="2"{dash}/>'
        )
        if edge.label:
            parts.append(
                f'<text x="{(x1 + x2) / 2:.0f}" y="{y1 - 6}" text-anchor="middle" '
                f'font-size="10" fill="#475569">{xml_escape(edge.label)}</text>'
            )
    # Paint containers first so nested boxes never cover their parent's label,
    # and put big-container labels in the top-left corner instead of centered.
    ordered = sorted(diagram.nodes, key=lambda node: node.w * node.h, reverse=True)
    for node in ordered:
        label = node.label if len(node.label) <= 22 else node.label[:21] + "…"
        if node.w >= 300:
            label_svg = (
                f'<text x="{node.x + 14}" y="{node.y + 20}" font-size="12" '
                f'font-weight="700" fill="#64748B">{xml_escape(label)}</text>'
            )
            sub_svg = ""
        else:
            label_svg = (
                f'<text x="{node.x + node.w / 2:.0f}" y="{node.y + node.h / 2 - 2:.0f}" '
                f'text-anchor="middle" font-size="12" font-weight="700" fill="#0F172A">'
                f"{xml_escape(label)}</text>"
            )
            sub_svg = (
                f'<text x="{node.x + node.w / 2:.0f}" y="{node.y + node.h / 2 + 14:.0f}" '
                f'text-anchor="middle" font-size="10" fill="#475569">'
                f"{xml_escape(node.sub)}</text>"
            )
        parts.append(
            f'<rect x="{node.x}" y="{node.y}" width="{node.w}" height="{node.h}" rx="10" '
            f'fill="{node.fill}" stroke="{node.stroke}" stroke-width="1.5"/>'
            + label_svg
            + sub_svg
        )
    parts.append(
        f'<text x="{diagram.width / 2:.0f}" y="{diagram.height - 12}" text-anchor="middle" '
        f'font-size="11" fill="#64748B">{xml_escape(diagram.caption)}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def _render_mxfile(diagram: _Diagram) -> str:
    cells = [
        '<mxCell id="0"/>',
        '<mxCell id="1" parent="0"/>',
    ]
    ids = {node.id: str(index + 2) for index, node in enumerate(diagram.nodes)}
    for node in diagram.nodes:
        label = f"{node.label}&lt;br&gt;{node.sub}" if node.sub else node.label
        cells.append(
            f'<mxCell id="{ids[node.id]}" value="{xml_escape(label, entities=False)}" '
            f'style="rounded=1;fillColor={node.fill};strokeColor={node.stroke};'
            f'fontColor=#0F172A;fontSize=12;" vertex="1" parent="1">'
            f'<mxGeometry x="{node.x}" y="{node.y}" width="{node.w}" height="{node.h}" '
            'as="geometry"/></mxCell>'
        )
    edge_id = len(diagram.nodes) + 2
    for edge in diagram.edges:
        style = "strokeColor=#94A3B8;strokeWidth=2;endArrow=block;"
        if edge.dashed:
            style += "dashed=1;"
        cells.append(
            f'<mxCell id="{edge_id}" value="{xml_escape(edge.label)}" style="{style}" '
            f'edge="1" parent="1" source="{ids[edge.source]}" target="{ids[edge.target]}">'
            '<mxGeometry relative="1" as="geometry"/></mxCell>'
        )
        edge_id += 1
    inner = "".join(cells)
    return (
        f'<mxfile><diagram name="{xml_escape(diagram.title)}">'
        f"<mxGraphModel><root>{inner}</root></mxGraphModel>"
        "</diagram></mxfile>"
    )


def tool_diagram(spec: str, stack_label: str) -> dict:
    diagram = _diagram_spec(spec, stack_label)
    return {
        "title": diagram.title,
        "svg": _render_svg(diagram),
        "drawio_xml": _render_mxfile(diagram),
    }


# ---------------------------------------------------------------------------
# Responder (prompt-chaining step 3)
# ---------------------------------------------------------------------------

_FOLLOWUPS = {
    "explain": ["Draw it as a diagram", "Where does the analogy break?", "Quiz me on this"],
    "compare": ["Draw the lifecycle", "Which should I learn first?", "Quiz me"],
    "plan": ["Draw my next lesson", "Why this order?", "Quiz me on it"],
    "quiz": ["Explain it again", "Draw it", "What should I learn next?"],
    "diagram": ["Explain it in words", "Quiz me on this", "What unlocks next?"],
}


def _respond(
    db: Session,
    analysis: Analysis,
    stack_id: str,
    stack_label: str,
    route: Route,
    message: str,
    resolved: Settings,
) -> tuple[dict, str]:
    if resolved.llm_configured:
        try:
            return _llm_respond(db, analysis, stack_id, stack_label, route, message, resolved)
        except Exception:  # noqa: BLE001 — any agent failure degrades gracefully
            payload = _fallback_respond(db, analysis, stack_id, stack_label, route)
            note = "\n\n_(The live model was unreachable, "
            "so this is the curated answer.)_"
            payload["reply"] += note
            return payload, "fallback"
    return _fallback_respond(db, analysis, stack_id, stack_label, route), "fallback"


def _fallback_respond(
    db: Session,
    analysis: Analysis,
    stack_id: str,
    stack_label: str,
    route: Route,
) -> dict:
    status = _tool_status(db, analysis.id)
    diagram = None
    quiz = None

    if route.intent == "plan":
        if status["next"]:
            reply = (
                f"Start with **{status['next']}** — its prerequisites are complete. "
                f"You have {status['done']} of {status['total']} lessons mastered"
                + (f" and {status['in_progress']} in progress." if status["in_progress"] else ".")
                + " Each lesson unlocks the next once you pass its check."
            )
        else:
            reply = "Every lesson is mastered. Review any track, or start a new goal."
    elif route.intent == "quiz":
        code = route.concept_code or "TF-01"
        data = _tool_quiz(code)
        title = concepts.concept_index()[code].title
        options = "\n".join(
            f"{chr(65 + i)}. {option}" for i, option in enumerate(data["options"])
        )
        reply = (
            f"Practice check on **{title}** (practice only — it never moves progress):\n\n"
            f"{data['question']}\n\n{options}\n\n"
            "Tap an answer in your head, then open the lesson to reveal it — "
            "the real check is what unlocks progress."
        )
        quiz = {
            "question": data["question"],
            "options": data["options"],
            "answer": data["answer"],
            "explanation": data["explanation"],
        }
    elif route.intent == "compare" and route.concept_code and route.other_code:
        first = _tool_explain(route.concept_code, stack_id)
        second = _tool_explain(route.other_code, stack_id)
        reply = (
            f"**{first['title']}**: {first['idea']}\n\n"
            f"**{second['title']}**: {second['idea']}\n\n"
            f"The split: {first['title']} sets things up, {second['title']} acts on them. "
            "Open either lesson and pass its check to climb."
        )
    else:
        code = route.concept_code or (status["next_code"] or "TF-01")
        info = _tool_explain(code, stack_id)
        anchor = (
            f" In your {stack_label}, think **{info['anchor_label']}** — {info['anchor_note']}"
            if info["anchor_label"]
            else ""
        )
        reply = (
            f"**{info['title']}**: {info['idea']}{anchor}\n\n"
            f"Where it breaks: {info['boundary']}"
        )

    if route.wants_diagram:
        spec = route.diagram_spec or _spec_for_concept(route.concept_code)
        diagram = tool_diagram(spec, stack_label)
        reply += "\n\nDiagram attached — download the `.drawio` file to edit it."

    return {
        "reply": reply,
        "diagram": diagram,
        "quiz": quiz,
        "followups": list(_FOLLOWUPS.get(route.intent, _FOLLOWUPS["explain"])),
    }


def _spec_for_concept(concept_code: str | None) -> str:
    if not concept_code:
        return "lifecycle"
    if concept_code.startswith("AW-"):
        if concept_code in ("AW-05", "AW-06", "AW-08"):
            return "vpc"
        if concept_code in ("AW-01", "AW-03", "AW-04"):
            return "iam"
        return "vpc"
    if concept_code == "TF-07":
        return "state"
    if concept_code in ("TF-01", "TF-03", "TF-11"):
        return "concept"
    return "lifecycle"


def diagram_out(value: object) -> ChatDiagramOut | None:
    if not isinstance(value, dict):
        return None
    try:
        return ChatDiagramOut(
            title=str(value.get("title", "Diagram")),
            svg=str(value.get("svg", "")),
            drawio_xml=str(value.get("drawio_xml", "")),
        )
    except Exception:  # noqa: BLE001 — malformed cached payloads degrade to no diagram
        return None


def quiz_out(value: object) -> ChatQuizOut | None:
    if not isinstance(value, dict):
        return None
    try:
        return ChatQuizOut(
            question=str(value.get("question", "")),
            options=[str(item) for item in value.get("options", [])],
            answer=int(value.get("answer", 0)),
            explanation=str(value.get("explanation", "")),
        )
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------------------
# LLM path: same provider as bridges/quiz, with a small tool loop
# ---------------------------------------------------------------------------

_CHAT_SYSTEM = (
    "You tutor Terraform to a developer, in their background stack's vocabulary. "
    "Be concrete and short. Cite concept codes like TF-08 when relevant. "
    "Never invent Terraform features. Only call generate_diagram when the learner "
    "explicitly asked for a drawing (draw/diagram/visual/chart). Otherwise "
    "answer in words, never proactively attach a diagram."
)

_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "explain_concept",
            "description": "Get the curated idea, boundary and stack anchor for a concept.",
            "parameters": {
                "type": "object",
                "properties": {"concept_code": {"type": "string"}},
                "required": ["concept_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "learning_status",
            "description": "Next lesson, queue and mastery counts for this analysis.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_diagram",
            "description": (
                "Render a structural diagram. ONLY call this when the learner "
                "explicitly asked for a drawing. "
                "Spec: lifecycle, vpc, iam, state, concept."
            ),
            "parameters": {
                "type": "object",
                "properties": {"spec": {"type": "string"}},
                "required": ["spec"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "make_quiz",
            "description": "Build a practice check for a concept (practice only).",
            "parameters": {
                "type": "object",
                "properties": {"concept_code": {"type": "string"}},
                "required": ["concept_code"],
            },
        },
    },
]


def _llm_respond(
    db: Session,
    analysis: Analysis,
    stack_id: str,
    stack_label: str,
    route: Route,
    message: str,
    resolved: Settings,
) -> tuple[dict, str]:
    messages: list[dict] = [
        {"role": "system", "content": _CHAT_SYSTEM},
        {
            "role": "system",
            "content": (
                f"Learner background: {stack_label} ({stack_id}). "
                f"Scoped concept: {route.concept_code or 'none'}."
            ),
        },
        {"role": "user", "content": message[:1000]},
    ]
    diagram = None
    quiz = None
    for _ in range(3):
        answer = _chat_llm(messages, resolved)
        calls = answer.get("tool_calls") or []
        if not calls:
            reply = str(answer.get("content") or "").strip()
            break
        messages.append(
            {
                "role": "assistant",
                "content": answer.get("content") or "",
                "tool_calls": calls,
            }
        )
        for call in calls:
            name = (call.get("function") or {}).get("name", "")
            try:
                args = json.loads((call.get("function") or {}).get("arguments", "{}"))
            except ValueError:
                args = {}
            result = _run_tool(db, analysis, stack_id, stack_label, name, args)
            if name == "generate_diagram" and isinstance(result, dict) and result.get("svg"):
                diagram = result
            if name == "make_quiz" and isinstance(result, dict) and result.get("question"):
                quiz = result
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.get("id", ""),
                    "content": json.dumps(result)[:4000],
                }
            )
    else:
        reply = "Here's what I found — open the lesson to go deeper."
    if not reply:
        reply = "Here's what I found — open the lesson to go deeper."
    return {
        "reply": reply,
        "diagram": diagram,
        "quiz": quiz,
        "followups": list(_FOLLOWUPS.get(route.intent, _FOLLOWUPS["explain"])),
    }, "llm"


def _run_tool(
    db: Session,
    analysis: Analysis,
    stack_id: str,
    stack_label: str,
    name: str,
    args: dict,
) -> dict:
    if name == "generate_diagram":
        spec = str(args.get("spec", "lifecycle"))
        if spec not in {"lifecycle", "vpc", "iam", "state", "concept"}:
            spec = "lifecycle"
        return tool_diagram(spec, stack_label)
    if name == "make_quiz":
        code = str(args.get("concept_code", "TF-01"))
        if code not in concepts.concept_index():
            code = "TF-01"
        return _tool_quiz(code)
    if name == "learning_status":
        return _tool_status(db, analysis.id)
    code = str(args.get("concept_code", "TF-01"))
    if code not in concepts.concept_index():
        code = "TF-01"
    return _tool_explain(code, stack_id)


def _chat_llm(messages: list[dict], resolved: Settings) -> dict:
    import urllib.request

    body = json.dumps(
        {
            "model": resolved.llm_model,
            "temperature": resolved.llm_temperature,
            "tools": _TOOLS,
            "messages": messages,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        resolved.llm_base_url.rstrip("/") + "/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {resolved.llm_api_key.get_secret_value()}",
            "User-Agent": "bridgeform/0.1",
            "x-opencode-session": "bridgeform-demo",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=resolved.llm_timeout_seconds) as response:
        raw = json.loads(response.read().decode("utf-8"))
    return raw["choices"][0]["message"]


def _llm_text(messages: list[dict], resolved: Settings) -> str:
    import urllib.request

    body = json.dumps(
        {
            "model": resolved.llm_model,
            "temperature": resolved.llm_temperature,
            "messages": messages,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        resolved.llm_base_url.rstrip("/") + "/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {resolved.llm_api_key.get_secret_value()}",
            "User-Agent": "bridgeform/0.1",
            "x-opencode-session": "bridgeform-demo",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=resolved.llm_timeout_seconds) as response:
        raw = json.loads(response.read().decode("utf-8"))
    return str(raw["choices"][0]["message"].get("content") or "")


def _llm_json(messages: list[dict], resolved: Settings) -> dict:
    return agent_service._parse_json(_llm_text(messages, resolved))


# ---------------------------------------------------------------------------
# Streaming: ChatGPT-style progressive replies over SSE
# ---------------------------------------------------------------------------


def _chunk_words(text: str, size: int = 4) -> list[str]:
    words = text.split()
    if not words:
        return [text]
    return [
        " ".join(words[i : i + size]) + (" " if i + size < len(words) else "")
        for i in range(0, len(words), size)
    ]


def _chat_llm_stream(messages: list[dict], resolved: Settings):
    """Yield content deltas from an OpenAI-compatible SSE stream."""
    import urllib.request

    body = json.dumps(
        {
            "model": resolved.llm_model,
            "temperature": resolved.llm_temperature,
            "stream": True,
            "tools": _TOOLS,
            "messages": messages,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        resolved.llm_base_url.rstrip("/") + "/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "Authorization": f"Bearer {resolved.llm_api_key.get_secret_value()}",
            "User-Agent": "bridgeform/0.1",
            "x-opencode-session": "bridgeform-demo",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=resolved.llm_timeout_seconds) as response:
        buffer = b""
        while True:
            piece = response.read(1024)
            if not piece:
                break
            buffer += piece
            while b"\n" in buffer:
                raw_line, buffer = buffer.split(b"\n", 1)
                line = raw_line.strip()
                if not line or not line.startswith(b"data:"):
                    continue
                data = line[5:].strip()
                if data == b"[DONE]":
                    return
                try:
                    obj = json.loads(data.decode("utf-8"))
                except ValueError:
                    continue
                choices = obj.get("choices") or []
                if not choices:
                    continue
                delta = (choices[0].get("delta") or {}).get("content")
                # Some gateways send message.content even in stream mode.
                if delta is None:
                    delta = (choices[0].get("message") or {}).get("content")
                if delta:
                    yield str(delta)
                if choices[0].get("finish_reason"):
                    # Keep draining [DONE]; the outer loop exits on EOF.
                    continue


def _stream_context(
    db: Session, analysis: Analysis, stack_id: str, stack_label: str, route: Route
) -> tuple[str, dict | None, dict | None]:
    """Run local tools once (no LLM) and build the prompt context + attachments."""
    status = _tool_status(db, analysis.id)
    diagram = None
    quiz = None
    bits: list[str] = []
    if route.intent == "plan":
        if status["next"]:
            nxt = f"Next lesson: {status['next']} ({status['next_code']})."
        else:
            nxt = "All lessons mastered."
        queue = ", ".join(status["queue"][:3])
        bits.append(
            f"{nxt} Done {status['done']}/{status['total']}. Queue: {queue}."
        )
    elif route.intent == "quiz":
        code = route.concept_code or "TF-01"
        data = _tool_quiz(code)
        quiz = {
            "question": data["question"],
            "options": data["options"],
            "answer": data["answer"],
            "explanation": data["explanation"],
        }
        title = concepts.concept_index()[code].title
        options = " | ".join(data["options"])
        bits.append(f"Practice check for {title} ({code}): {data['question']} Options: {options}")
    elif route.intent == "compare" and route.concept_code and route.other_code:
        first = _tool_explain(route.concept_code, stack_id)
        second = _tool_explain(route.other_code, stack_id)
        bits.append(f"{first['title']}: {first['idea']} Boundary: {first['boundary']}")
        bits.append(f"{second['title']}: {second['idea']} Boundary: {second['boundary']}")
    else:
        code = route.concept_code or (status["next_code"] or "TF-01")
        info = _tool_explain(code, stack_id)
        anchor = ""
        if info["anchor_label"]:
            anchor = (
                f" Anchor in {stack_label}: {info['anchor_label']}"
                f" — {info['anchor_note']}."
            )
        bits.append(
            f"{info['title']} ({code}): {info['idea']}.{anchor}"
            f" Boundary: {info['boundary']}"
        )
    if route.wants_diagram:
        spec = route.diagram_spec or _spec_for_concept(route.concept_code)
        diagram = tool_diagram(spec, stack_label)
        bits.append(
            "Diagram is attached separately;"
            " do not describe it box by box."
        )
    return ("\n".join(bits)[:3000], diagram, quiz)


def chat_stream_events(
    db: Session,
    analysis_id: int,
    message: str,
    concept_code: str | None = None,
    conversation_id: str | None = None,
    settings: Settings | None = None,
):
    """Yield SSE-ready dicts: status → meta → token* → done (or error).

    Fast by design: routing uses keyword rules only (no LLM classify call) and
    the responder makes ONE streaming LLM call instead of the 3-call tool loop.
    """
    from app.models.db import Analysis as _Analysis

    resolved = settings or get_settings()
    analysis = db.get(_Analysis, analysis_id)
    if analysis is None:
        yield {"type": "error", "message": f"Analysis {analysis_id} not found"}
        return
    if concept_code is not None and concepts.concept_index().get(concept_code) is None:
        yield {"type": "error", "message": f"Concept {concept_code} not found"}
        return

    yield {"type": "status", "message": "Understanding your question…"}
    conversation = _load_or_create(db, analysis_id, concept_code, conversation_id)
    stack = concepts.get_stack(analysis.stack_id)
    stack_id = stack.id if stack else concepts.default_stack_id()
    stack_label = stack.label if stack else stack_id

    # Rule router only here: saves the extra LLM classify round-trip, so the
    # first token arrives ~one call sooner than the non-streaming endpoint.
    lowered = message.lower()
    draw_words = (
        "draw",
        "diagram",
        "visual",
        "chart",
        "map it",
        "show me how",
        "draw it",
    )
    route = _rule_route(
        lowered,
        concept_code or conversation.concept_code,
        None,
        _topic_spec(lowered),
        any(w in lowered for w in draw_words),
    )

    yield {"type": "status", "message": "Checking cache…"}
    cache_key = _cache_key(stack_id, route, message, db, analysis_id)
    cached = _cache_get(db, cache_key) if cache_key else None
    if cached is not None:
        payload = cached
        yield {
            "type": "meta",
            "mode": payload.get("mode", "fallback"),
            "conversation_id": conversation.id,
            "diagram": payload.get("diagram"),
            "quiz": payload.get("quiz"),
            "followups": list(payload.get("followups", [])),
        }
        for chunk in _chunk_words(str(payload.get("reply", ""))):
            yield {"type": "token", "text": chunk}
        turns = _append_turn(db, conversation, message, payload)
        history = [
            ChatTurnOut(
                role=t["role"],
                content=str(t["content"]),
                diagram=diagram_out(t.get("diagram")),
                quiz=quiz_out(t.get("quiz")),
            )
            for t in turns
        ]
        yield {
            "type": "done",
            "mode": payload.get("mode", "fallback"),
            "conversation_id": conversation.id,
            "reply": str(payload.get("reply", "")),
            "diagram": payload.get("diagram"),
            "quiz": payload.get("quiz"),
            "followups": list(payload.get("followups", [])),
            "compacted": False,
            "history": [h.model_dump() for h in history],
        }
        return

    yield {"type": "status", "message": "Gathering Terraform context…"}
    context, diagram, quiz = _stream_context(
        db, analysis, stack_id, stack_label, route
    )
    followups = list(_FOLLOWUPS.get(route.intent, _FOLLOWUPS["explain"]))

    if not resolved.llm_configured:
        payload = _fallback_respond(db, analysis, stack_id, stack_label, route)
        yield {
            "type": "meta",
            "mode": "fallback",
            "conversation_id": conversation.id,
            "diagram": payload.get("diagram"),
            "quiz": payload.get("quiz"),
            "followups": list(payload.get("followups", [])),
        }
        for chunk in _chunk_words(str(payload["reply"])):
            yield {"type": "token", "text": chunk}
        if cache_key:
            _cache_put(db, cache_key, {**payload, "mode": "fallback"})
        turns = _append_turn(db, conversation, message, payload)
        history = [
            ChatTurnOut(
                role=t["role"],
                content=str(t["content"]),
                diagram=diagram_out(t.get("diagram")),
                quiz=quiz_out(t.get("quiz")),
            )
            for t in turns
        ]
        yield {
            "type": "done",
            "mode": "fallback",
            "conversation_id": conversation.id,
            "reply": str(payload["reply"]),
            "diagram": payload.get("diagram"),
            "quiz": payload.get("quiz"),
            "followups": list(payload.get("followups", [])),
            "compacted": False,
            "history": [h.model_dump() for h in history],
        }
        return

    scope = route.concept_code or "none"
    messages = [
        {"role": "system", "content": _CHAT_SYSTEM},
        {
            "role": "system",
            "content": (
                f"Learner background: {stack_label} ({stack_id}). "
                f"Scoped concept: {scope}. Intent: {route.intent}."
            ),
        },
        {
            "role": "system",
            "content": f"Curated context (do not contradict): {context}",
        },
        {"role": "user", "content": message[:1000]},
    ]
    yield {
        "type": "meta",
        "mode": "llm",
        "conversation_id": conversation.id,
        "diagram": diagram,
        "quiz": quiz,
        "followups": followups,
    }
    yield {"type": "status", "message": "Asking the model…"}
    full = ""
    try:
        for delta in _chat_llm_stream(messages, resolved):
            full += delta
            yield {"type": "token", "text": delta}
        if not full.strip():
            raise ValueError("empty stream")
        payload = {"reply": full, "diagram": diagram, "quiz": quiz, "followups": followups}
        mode = "llm"
    except Exception:
        payload = _fallback_respond(db, analysis, stack_id, stack_label, route)
        payload["reply"] += (
            "\n\n_(The live model was unreachable,"
            " so this is the curated answer.)_"
        )
        mode = "fallback"
        yield {
            "type": "meta",
            "mode": mode,
            "conversation_id": conversation.id,
            "diagram": payload.get("diagram"),
            "quiz": payload.get("quiz"),
            "followups": list(payload.get("followups", [])),
        }
        for chunk in _chunk_words(str(payload["reply"])):
            full += chunk
            yield {"type": "token", "text": chunk}
        payload = {
            "reply": full,
            "diagram": payload.get("diagram"),
            "quiz": payload.get("quiz"),
            "followups": list(payload.get("followups", [])),
        }
    if cache_key:
        _cache_put(db, cache_key, {**payload, "mode": mode})
    turns = _append_turn(db, conversation, message, payload)
    compacted = _maybe_compact(db, conversation, resolved)
    if compacted:
        turns = [dict(t) for t in conversation.turns if isinstance(t, dict)]
    history = [
        ChatTurnOut(
            role=t["role"],
            content=str(t["content"]),
            diagram=diagram_out(t.get("diagram")),
            quiz=quiz_out(t.get("quiz")),
        )
        for t in turns
    ]
    yield {
        "type": "done",
        "mode": mode,
        "conversation_id": conversation.id,
        "reply": str(payload["reply"]),
        "diagram": payload.get("diagram"),
        "quiz": payload.get("quiz"),
        "followups": list(payload.get("followups", [])),
        "compacted": compacted,
        "history": [h.model_dump() for h in history],
    }


def chat_stream_sse(
    db: Session,
    analysis_id: int,
    message: str,
    concept_code: str | None = None,
    conversation_id: str | None = None,
    settings: Settings | None = None,
):
    """Format chat_stream_events() as SSE lines for StreamingResponse."""
    events = chat_stream_events(
        db, analysis_id, message, concept_code, conversation_id, settings
    )
    for event in events:
        yield f"data: {json.dumps(event)}\n\n"
