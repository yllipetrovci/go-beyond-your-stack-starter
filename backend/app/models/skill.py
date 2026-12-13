"""Models for the skill catalog loaded from skills.json."""

from pydantic import BaseModel, Field


class Skill(BaseModel):
    id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=100)
    parent_id: int | None = Field(default=None, ge=1)


class SkillListResponse(BaseModel):
    total: int = Field(ge=0)
    items: list[Skill]
