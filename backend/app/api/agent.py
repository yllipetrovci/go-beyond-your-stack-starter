"""Agent endpoints: personalized bridge and quiz, with curated fallback."""

from fastapi import APIRouter, HTTPException

from app.models.agent import (
    AgentBridgeOut,
    AgentBridgeRequest,
    AgentQuizOut,
    AgentQuizRequest,
)
from app.services import agent, concepts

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


def _require_stack(stack_id: str) -> None:
    if concepts.get_stack(stack_id) is None:
        raise HTTPException(status_code=422, detail=f"Unknown background: {stack_id}")
