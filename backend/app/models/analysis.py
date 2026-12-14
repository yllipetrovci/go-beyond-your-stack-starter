"""Request and response models for gap analyses and maturity progress."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ConceptStatus = Literal["skip", "brushup", "learn"]
Confidence = Literal["high", "medium", "low"]
ConceptTrack = Literal["foundations", "security", "scale", "cost"]


class AnalysisCreate(BaseModel):
    profile_id: int = Field(ge=1)
    stack_id: str | None = Field(default=None, max_length=40)


class ConceptPatch(BaseModel):
    status: ConceptStatus | None = None
    excluded: bool | None = None


class ConceptProgress(BaseModel):
    """Advance (or rewind) a concept's maturity within its start/target range.

    Forward moves must carry a passed check: the id returned by the check
    endpoint plus the answer that was verified. Rewinds need no check.
    """

    delta: float = Field(default=1.0, ge=-5, le=5)
    check_id: str | None = Field(default=None, max_length=36)
    answer_index: int | None = Field(default=None, ge=0)


class ConceptCheckOut(BaseModel):
    """A lesson check without the answer, so the learner has to try."""

    id: str
    concept_code: str
    mode: Literal["llm", "fallback"]
    question: str
    options: list[str]


class ConceptCheckAnswer(BaseModel):
    answer_index: int = Field(ge=0)


class ConceptCheckAnswerOut(BaseModel):
    """The verdict on an attempt. The correct index and the explanation are
    withheld until the learner gets it right, so progress cannot be guessed."""

    correct: bool
    explanation: str


class ConceptResultOut(BaseModel):
    code: str
    title: str
    domain: str
    track: ConceptTrack = "foundations"
    effort_minutes: int
    status: ConceptStatus
    confidence: Confidence | None
    score: float
    rationale: str
    source_skill: str | None
    prerequisites: list[str]
    overridden: bool
    excluded: bool
    # Maturity model (0-5). progress is 0..1 and gap is target - start.
    start_maturity: float
    target_maturity: float
    current_maturity: float
    gap: float
    progress: float
    # Teaching content for the chosen background.
    idea: str = ""
    anchor_label: str | None = None


class AnalysisSummaryOut(BaseModel):
    total_concepts: int
    skipped: int
    brushup: int
    learn: int
    excluded: int
    estimated_minutes: int
    total_minutes: int
    minutes_saved: int
    # Maturity aggregates, weighted by concept effort.
    start_maturity: float
    current_maturity: float
    target_maturity: float
    progress_pct: float
    remaining_minutes: int


class AnalysisOut(BaseModel):
    id: int
    profile_id: int
    created_at: datetime
    model: str
    stack_id: str
    summary: AnalysisSummaryOut
    concepts: list[ConceptResultOut]
