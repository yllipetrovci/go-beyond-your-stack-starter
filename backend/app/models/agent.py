"""Request and response models for the agent bridge and quiz endpoints."""

from datetime import datetime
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


class TrackPlanOut(BaseModel):
    """One track in the goal's learning order. Priority 1 goes first."""

    track: str = Field(min_length=1, max_length=20)
    priority: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=200)


class AgentTracksRequest(BaseModel):
    goal_id: str = Field(default="aws-foundations", max_length=40)
    goal_title: str = Field(default="", max_length=160)
    stack_id: str = Field(default="typescript", max_length=40)
    notes: str = Field(default="", max_length=500)


class AgentTracksOut(BaseModel):
    """Track order for a goal. Mocked per goal for now; a real LLM will
    generate this dynamically once it is wired up (see services.agent.tracks)."""

    mode: AgentMode
    goal_id: str
    tracks: list[TrackPlanOut]
    error: str | None = None


class ChatDiagramOut(BaseModel):
    """A diagram answering a structural question: SVG preview plus draw.io source."""

    title: str
    svg: str = Field(min_length=1)
    drawio_xml: str = Field(min_length=1)


class ChatQuizOut(BaseModel):
    """A practice check. Labeled practice-only: it never moves progress."""

    question: str
    options: list[str] = Field(min_length=2)
    answer: int = Field(ge=0)
    explanation: str


class ChatTurnOut(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    diagram: ChatDiagramOut | None = None
    quiz: ChatQuizOut | None = None


class AgentConversationSummary(BaseModel):
    id: str
    analysis_id: int
    concept_code: str | None = None
    preview: str = ""
    turn_count: int = 0
    updated_at: datetime | None = None


class AgentConversationListOut(BaseModel):
    conversations: list[AgentConversationSummary]


class AgentChatRequest(BaseModel):
    analysis_id: int = Field(ge=1)
    concept_code: str | None = Field(default=None, max_length=20)
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: str | None = Field(default=None, max_length=36)


class AgentChatOut(BaseModel):
    mode: AgentMode
    conversation_id: str
    reply: str
    diagram: ChatDiagramOut | None = None
    quiz: ChatQuizOut | None = None
    suggested_followups: list[str] = Field(default_factory=list)
    compacted: bool = False
    history: list[ChatTurnOut] = Field(default_factory=list)
    error: str | None = None
