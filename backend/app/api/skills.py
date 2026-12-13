"""Skill catalog endpoints: list, filter, and fetch one skill."""

from fastapi import APIRouter, HTTPException, Path, Query

from app.models.skill import Skill, SkillListResponse
from app.services import catalog

router = APIRouter(prefix="/api/skills", tags=["skills"])


@router.get(
    "",
    response_model=SkillListResponse,
    summary="List skills, optionally filtered by parent or name",
)
def list_skills(
    parent_id: int | None = Query(default=None, ge=1),
    q: str | None = Query(default=None, min_length=1, max_length=50),
) -> SkillListResponse:
    items = catalog.find_skills(parent_id=parent_id, text=q)
    return SkillListResponse(total=len(items), items=items)


@router.get(
    "/{skill_id}",
    response_model=Skill,
    summary="Get one skill by id",
)
def get_skill(skill_id: int = Path(ge=1)) -> Skill:
    skill = catalog.get_skill(skill_id)
    if skill is None:
        raise HTTPException(status_code=404, detail=f"Skill {skill_id} not found")
    return skill
