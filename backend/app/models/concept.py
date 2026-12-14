"""Models for the concept graph, transfer rules, bridges and stacks."""

from typing import Literal

from pydantic import BaseModel, Field


class Concept(BaseModel):
    code: str = Field(min_length=3, max_length=20)
    title: str = Field(min_length=1, max_length=160)
    domain: Literal["terraform", "aws"]
    track: Literal["foundations", "security", "scale", "cost"] = "foundations"
    effort_minutes: int = Field(default=20, gt=0, le=240)
    target_maturity: float = Field(default=4, ge=0, le=5)
    summary: str
    prerequisites: list[str] = Field(default_factory=list)


class TransferRule(BaseModel):
    source_skill_ids: list[int] = Field(min_length=1)
    concept_code: str
    strength: Literal["high", "medium", "low"]
    analogy: str = Field(min_length=1, max_length=300)


class Anchor(BaseModel):
    """One way a concept shows up in a particular background."""

    label: str = Field(min_length=1, max_length=80)
    snippet: str = Field(min_length=1, max_length=400)
    note: str = Field(min_length=1, max_length=300)


class Bridge(BaseModel):
    """The teaching content for one concept, independent of the learner."""

    code: str
    idea: str = Field(min_length=1)
    boundary: str = Field(min_length=1)
    plain: str = ""
    anchors: dict[str, Anchor] = Field(default_factory=dict)


class Stack(BaseModel):
    """A background the learner can map Terraform onto."""

    id: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=80)
    short: str = Field(min_length=1, max_length=12)
    tagline: str = Field(min_length=1, max_length=120)
    skills: list[int] = Field(default_factory=list)


class StackListResponse(BaseModel):
    items: list[Stack]


class AnchorOut(BaseModel):
    stack_id: str
    label: str
    snippet: str
    note: str


class ConceptBridgeOut(BaseModel):
    code: str
    title: str
    domain: str
    idea: str
    boundary: str
    plain: str
    anchor: AnchorOut | None
    anchors: list[AnchorOut]


class ConceptBridgeListResponse(BaseModel):
    stack_id: str
    items: list[ConceptBridgeOut]

