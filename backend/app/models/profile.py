"""Request and response models for profiles."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProfileSkillCreate(BaseModel):
    skill_id: int | None = Field(default=None, ge=1)
    name: str = Field(min_length=1, max_length=100)
    level: int = Field(ge=1, le=5)


class ProfileCreate(BaseModel):
    name: str = Field(default="", max_length=80)
    goal_id: str = Field(min_length=1, max_length=40)
    goal_title: str = Field(min_length=1, max_length=160)
    goal_detail: str = Field(default="", max_length=160)
    stack_id: str = Field(default="typescript", min_length=1, max_length=40)
    from_zero: bool = False
    notes: str = Field(default="", max_length=500)
    skills: list[ProfileSkillCreate] = Field(default_factory=list)


class ProfileSkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill_id: int | None
    name: str
    level: int
    source: str


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    goal_id: str
    goal_title: str
    goal_detail: str
    stack_id: str
    from_zero: bool
    notes: str
    created_at: datetime
    skills: list[ProfileSkillOut]
