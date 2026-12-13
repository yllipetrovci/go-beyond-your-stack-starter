"""Read-only endpoints for backgrounds, concepts and their bridges."""

from fastapi import APIRouter, HTTPException, Query

from app.models.concept import (
    ConceptBridgeListResponse,
    ConceptBridgeOut,
    StackListResponse,
)
from app.services import concepts

router = APIRouter(prefix="/api", tags=["concepts"])


@router.get(
    "/stacks",
    response_model=StackListResponse,
    summary="List the backgrounds a learner can map Terraform onto",
)
def list_stacks() -> StackListResponse:
    return StackListResponse(items=list(concepts.load_stacks()))


@router.get(
    "/concepts",
    response_model=ConceptBridgeListResponse,
    summary="List every concept with its bridge for one background",
)
def list_concepts(
    stack: str = Query(default="", description="Background id; defaults to the first"),
) -> ConceptBridgeListResponse:
    stack_id = _resolve_stack(stack)
    return ConceptBridgeListResponse(
        stack_id=stack_id,
        items=concepts.list_bridge_out(stack_id),
    )


@router.get(
    "/concepts/{concept_code}/bridge",
    response_model=ConceptBridgeOut,
    summary="The bridge card for one concept in one background",
)
def get_bridge(
    concept_code: str,
    stack: str = Query(default="", description="Background id; defaults to the first"),
) -> ConceptBridgeOut:
    stack_id = _resolve_stack(stack)
    bridge = concepts.to_bridge_out(concept_code, stack_id)
    if bridge is None:
        raise HTTPException(status_code=404, detail=f"Concept {concept_code} not found")
    return bridge


def _resolve_stack(stack: str) -> str:
    if not stack:
        return concepts.default_stack_id()
    if concepts.get_stack(stack) is None:
        raise HTTPException(status_code=422, detail=f"Unknown background: {stack}")
    return stack
