"""Request and response models for the agent bridge and quiz endpoints."""

from typing import Literal

from pydantic import BaseModel, Field

AgentMode = Literal["llm", "fallback"]


class QuizOut(BaseModel):
    question: str
    options: list[str] = Field(min_length=2)
    answer: int = Field(ge=0)
    explanation: str


class AgentBridgeRequest(BaseModel):
    concept_code: str = Field(min_length=3, max_length=20)
    stack_id: str = Field(default="typescript", max_length=40)
    notes: str = Field(default="", max_length=500)


class AgentQuizRequest(BaseModel):
    concept_code: str = Field(min_length=3, max_length=20)
    stack_id: str = Field(default="typescript", max_length=40)


class AgentBridgeOut(BaseModel):
    mode: AgentMode
    concept_code: str
    idea: str
    anchor_label: str | None
    anchor_snippet: str | None
    anchor_note: str | None
    boundary: str
    personalized: str
    quiz: QuizOut
    error: str | None = None


class AgentQuizOut(BaseModel):
    mode: AgentMode
    quiz: QuizOut
    error: str | None = None
