"""Agent endpoints: personalized bridge and quiz, with curated fallback."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.api.deps import DbSession
from app.models.agent import (
    AgentBridgeOut,
    AgentBridgeRequest,
    AgentChatOut,
    AgentChatRequest,
    AgentConversationListOut,
    AgentConversationSummary,
    AgentQuizOut,
    AgentQuizRequest,
    AgentTracksOut,
    AgentTracksRequest,
    ChatTurnOut,
)
from app.services import agent, agent_chat, concepts

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post(
    "/explain",
    response_model=AgentBridgeOut,
    summary="Personalize a concept with the agent (falls back to curated content)",
)
def explain(payload: AgentBridgeRequest) -> AgentBridgeOut:
    _require_stack(payload.stack_id)
    try:
        return agent.explain(
            payload.concept_code,
            payload.stack_id,
            payload.notes,
        )
    except concepts.ConceptError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/quiz",
    response_model=AgentQuizOut,
    summary="Generate a short check for a concept (falls back to deterministic)",
)
def quiz(payload: AgentQuizRequest) -> AgentQuizOut:
    _require_stack(payload.stack_id)
    try:
        return agent.quiz(payload.concept_code, payload.stack_id)
    except concepts.ConceptError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/tracks",
    response_model=AgentTracksOut,
    summary="Order the learning tracks for a goal (mocked; LLM plugs in here)",
)
def track_plan(payload: AgentTracksRequest) -> AgentTracksOut:
    _require_stack(payload.stack_id)
    return agent.tracks(payload.goal_id, payload.goal_title, payload.stack_id, payload.notes)


@router.post(
    "/chat",
    response_model=AgentChatOut,
    summary="Ask the learning agent (tools, cache and compaction built in)",
)
def chat(payload: AgentChatRequest, db: DbSession) -> AgentChatOut:
    try:
        return agent_chat.chat(
            db,
            payload.analysis_id,
            payload.message,
            concept_code=payload.concept_code,
            conversation_id=payload.conversation_id,
        )
    except agent_chat.AnalysisNotFound as exc:
        raise HTTPException(
            status_code=404, detail=f"Analysis {payload.analysis_id} not found"
        ) from exc
    except agent_chat.ConceptNotFound as exc:
        raise HTTPException(
            status_code=404, detail=f"Concept {payload.concept_code} not found"
        ) from exc


@router.post(
    "/chat/stream",
    summary="Ask the learning agent with ChatGPT-style token streaming (SSE)",
)
def chat_stream(payload: AgentChatRequest, db: DbSession) -> StreamingResponse:
    try:
        # Fail fast on unknown ids so the stream never opens for bad input.
        from app.services import concepts as _concepts

        if db.get(agent_chat.Analysis, payload.analysis_id) is None:
            raise HTTPException(
                status_code=404, detail=f"Analysis {payload.analysis_id} not found"
            )
        if payload.concept_code is not None and _concepts.concept_index().get(
            payload.concept_code
        ) is None:
            raise HTTPException(
                status_code=404, detail=f"Concept {payload.concept_code} not found"
            )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 — never open a stream on DB errors
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return StreamingResponse(
        agent_chat.chat_stream_sse(
            db,
            payload.analysis_id,
            payload.message,
            concept_code=payload.concept_code,
            conversation_id=payload.conversation_id,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get(
    "/conversations",
    response_model=AgentConversationListOut,
    summary="List persisted agent sessions for an analysis",
)
def list_conversations(
    analysis_id: int, db: DbSession, concept_code: str | None = None
) -> AgentConversationListOut:
    rows = agent_chat.list_conversations(db, analysis_id, concept_code)
    return AgentConversationListOut(
        conversations=[
            AgentConversationSummary(**agent_chat.conversation_summary(row)) for row in rows
        ]
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=AgentChatOut,
    summary="Resume a persisted agent conversation",
)
def resume_conversation(conversation_id: str, db: DbSession) -> AgentChatOut:
    conversation = agent_chat.get_conversation(db, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    turns = [t for t in conversation.turns if isinstance(t, dict)]
    history = [
        ChatTurnOut(
            role=t.get("role", "user"),
            content=str(t.get("content", "")),
            diagram=agent_chat.diagram_out(t.get("diagram")),
            quiz=agent_chat.quiz_out(t.get("quiz")),
        )
        for t in turns
    ]
    last_reply = next(
        (str(t.get("content", "")) for t in reversed(turns) if t.get("role") == "assistant"),
        "",
    )
    return AgentChatOut(
        mode="fallback",
        conversation_id=conversation.id,
        reply=last_reply,
        suggested_followups=[],
        compacted=False,
        history=history,
    )


@router.delete(
    "/conversations/{conversation_id}",
    summary="Delete one agent session",
)
def remove_conversation(conversation_id: str, db: DbSession) -> dict:
    if not agent_chat.delete_conversation(db, conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"removed": True}


def _require_stack(stack_id: str) -> None:
    if concepts.get_stack(stack_id) is None:
        raise HTTPException(status_code=422, detail=f"Unknown background: {stack_id}")
