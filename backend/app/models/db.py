"""Database tables for profiles, analyses and concept verdicts."""

import json
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), default="")
    goal_id: Mapped[str] = mapped_column(String(40))
    goal_title: Mapped[str] = mapped_column(String(160))
    goal_detail: Mapped[str] = mapped_column(String(160), default="")
    stack_id: Mapped[str] = mapped_column(String(40), default="typescript")
    from_zero: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    skills: Mapped[list["ProfileSkill"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ProfileSkill.id",
    )
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
    )


class ProfileSkill(Base):
    __tablename__ = "profile_skills"
    __table_args__ = (UniqueConstraint("profile_id", "skill_id", name="uq_profile_skill"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"), index=True)
    skill_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    name: Mapped[str] = mapped_column(String(100))
    level: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(20), default="catalog")

    profile: Mapped[Profile] = relationship(back_populates="skills")


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    model: Mapped[str] = mapped_column(String(60), default="deterministic-v1")
    stack_id: Mapped[str] = mapped_column(String(40), default="typescript")
    skipped: Mapped[int] = mapped_column(Integer, default=0)
    brushup: Mapped[int] = mapped_column(Integer, default=0)
    learn: Mapped[int] = mapped_column(Integer, default=0)
    excluded: Mapped[int] = mapped_column(Integer, default=0)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=0)
    total_minutes: Mapped[int] = mapped_column(Integer, default=0)

    profile: Mapped[Profile] = relationship(back_populates="analyses")
    scores: Mapped[list["ConceptScore"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
        order_by="ConceptScore.position",
    )


class ConceptScore(Base):
    __tablename__ = "concept_scores"
    __table_args__ = (UniqueConstraint("analysis_id", "concept_code", name="uq_analysis_concept"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("analyses.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    concept_code: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(160))
    domain: Mapped[str] = mapped_column(String(20))
    effort_minutes: Mapped[int] = mapped_column(Integer)
    start_maturity: Mapped[float] = mapped_column(Float, default=0.0)
    target_maturity: Mapped[float] = mapped_column(Float, default=4.0)
    current_maturity: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(10), default="learn")
    confidence: Mapped[str | None] = mapped_column(String(10), nullable=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    rationale: Mapped[str] = mapped_column(Text, default="")
    source_skill: Mapped[str | None] = mapped_column(String(100), nullable=True)
    prerequisites_json: Mapped[str] = mapped_column(Text, default="[]")
    overridden: Mapped[bool] = mapped_column(Boolean, default=False)
    excluded: Mapped[bool] = mapped_column(Boolean, default=False)

    analysis: Mapped[Analysis] = relationship(back_populates="scores")

    @property
    def prerequisites(self) -> list[str]:
        return json.loads(self.prerequisites_json)
