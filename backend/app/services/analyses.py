"""Persist analyses, maturity progress and expose their API representation."""

import json
from typing import cast

from sqlalchemy.orm import Session

from app.models.analysis import (
    AnalysisOut,
    AnalysisSummaryOut,
    ConceptCheckAnswerOut,
    ConceptCheckOut,
    ConceptPatch,
    ConceptResultOut,
    ConceptTrack,
)
from app.models.db import Analysis, ConceptCheck, ConceptScore, Profile
from app.services import agent, concepts
from app.services import analysis as scoring

ANALYSIS_MODEL = "deterministic-v1"


class AnalysisNotFound(LookupError):
    """Raised when an analysis id does not exist."""


class ConceptNotFound(LookupError):
    """Raised when a concept code is not part of an analysis."""


class CheckRequired(Exception):
    """Raised when a forward move arrives without a lesson check."""


class CheckNotFound(LookupError):
    """Raised when a lesson check id is unknown or belongs to another lesson."""


class CheckFailed(Exception):
    """Raised when the submitted answer is not the check's answer."""


def create_analysis(db: Session, profile: Profile, stack_id: str | None = None) -> Analysis:
    stack = concepts.get_stack(stack_id or profile.stack_id)
    resolved_stack = stack.id if stack else concepts.default_stack_id()

    verdicts = scoring.score_concepts(
        skills=profile.skills,
        concepts=concepts.load_concepts(),
        rules=concepts.load_rules(),
        from_zero=profile.from_zero,
    )

    analysis = Analysis(profile_id=profile.id, model=ANALYSIS_MODEL, stack_id=resolved_stack)
    db.add(analysis)
    db.flush()

    scores: list[ConceptScore] = []
    for position, verdict in enumerate(verdicts):
        score = ConceptScore(
            analysis_id=analysis.id,
            position=position,
            concept_code=verdict.concept.code,
            title=verdict.concept.title,
            domain=verdict.concept.domain,
            track=verdict.concept.track,
            effort_minutes=verdict.concept.effort_minutes,
            start_maturity=verdict.start_maturity,
            target_maturity=verdict.target_maturity,
            current_maturity=verdict.current_maturity,
            status=verdict.status,
            confidence=verdict.confidence,
            score=verdict.score,
            rationale=verdict.rationale,
            source_skill=verdict.source_skill,
            prerequisites_json=json.dumps(verdict.concept.prerequisites),
        )
        db.add(score)
        scores.append(score)

    db.flush()
    _apply_summary(analysis, scoring.summarize(scores))
    db.commit()
    db.refresh(analysis)
    return analysis


def get_analysis(db: Session, analysis_id: int) -> Analysis | None:
    return db.get(Analysis, analysis_id)


def patch_concept(
    db: Session,
    analysis_id: int,
    concept_code: str,
    patch: ConceptPatch,
) -> Analysis:
    analysis = get_analysis(db, analysis_id)
    if analysis is None:
        raise AnalysisNotFound(analysis_id)

    score = _score_or_404(analysis, concept_code)

    if patch.status is not None:
        score.status = patch.status
        score.overridden = True
        if patch.status == "skip":
            score.current_maturity = score.target_maturity
        elif patch.status == "brushup":
            score.current_maturity = max(score.start_maturity, score.target_maturity - 1)
        else:
            score.current_maturity = score.start_maturity
    if patch.excluded is not None:
        score.excluded = patch.excluded
        score.overridden = True

    _apply_summary(analysis, scoring.summarize(analysis.scores))
    db.commit()
    db.refresh(analysis)
    return analysis


def create_concept_check(
    db: Session,
    analysis_id: int,
    concept_code: str,
) -> ConceptCheck:
    """Create a stored lesson check; its answer never leaves the server."""
    analysis = get_analysis(db, analysis_id)
    if analysis is None:
        raise AnalysisNotFound(analysis_id)

    _score_or_404(analysis, concept_code)

    quiz = agent.quiz(concept_code, analysis.stack_id)
    check = ConceptCheck(
        analysis_id=analysis.id,
        concept_code=concept_code,
        mode=quiz.mode,
        question=quiz.quiz.question,
        options_json=json.dumps(quiz.quiz.options),
        answer_index=quiz.quiz.answer,
        explanation=quiz.quiz.explanation,
    )
    db.add(check)
    db.commit()
    db.refresh(check)
    return check


def answer_concept_check(
    db: Session,
    analysis_id: int,
    concept_code: str,
    check_id: str,
    answer_index: int,
) -> ConceptCheckAnswerOut:
    check = _find_check(db, analysis_id, concept_code, check_id)
    correct = check.answer_index == answer_index
    return ConceptCheckAnswerOut(
        correct=correct,
        explanation=check.explanation if correct else "",
    )


def advance_concept(
    db: Session,
    analysis_id: int,
    concept_code: str,
    delta: float,
    check_id: str | None = None,
    answer_index: int | None = None,
) -> Analysis:
    """Move a concept's current maturity and keep the verdict in sync with it.

    Moving forward is gated by a lesson check: the answer must match the one
    stored when the check was created. Rewinding is always allowed.
    """
    analysis = get_analysis(db, analysis_id)
    if analysis is None:
        raise AnalysisNotFound(analysis_id)

    score = _score_or_404(analysis, concept_code)
    check: ConceptCheck | None = None

    if delta > 0:
        check = _require_passed_check(db, analysis, concept_code, check_id, answer_index)

    bounded = min(max(score.current_maturity + delta, score.start_maturity), score.target_maturity)
    score.current_maturity = bounded
    score.status = scoring.band_for(score.current_maturity, score.target_maturity)

    if check is not None:
        db.delete(check)

    _apply_summary(analysis, scoring.summarize(analysis.scores))
    db.commit()
    db.refresh(analysis)
    return analysis


def check_out(check: ConceptCheck) -> ConceptCheckOut:
    return ConceptCheckOut(
        id=check.id,
        concept_code=check.concept_code,
        mode=check.mode,
        question=check.question,
        options=check.options,
    )


def _require_passed_check(
    db: Session,
    analysis: Analysis,
    concept_code: str,
    check_id: str | None,
    answer_index: int | None,
) -> ConceptCheck:
    if not check_id or answer_index is None:
        raise CheckRequired

    check = _find_check(db, analysis.id, concept_code, check_id)
    if check.answer_index != answer_index:
        raise CheckFailed
    return check


def _find_check(
    db: Session,
    analysis_id: int,
    concept_code: str,
    check_id: str,
) -> ConceptCheck:
    check = db.get(ConceptCheck, check_id)
    if check is None or check.analysis_id != analysis_id or check.concept_code != concept_code:
        raise CheckNotFound(check_id)
    return check


def to_out(analysis: Analysis) -> AnalysisOut:
    summary = scoring.summarize(analysis.scores)
    return AnalysisOut(
        id=analysis.id,
        profile_id=analysis.profile_id,
        created_at=analysis.created_at,
        model=analysis.model,
        stack_id=analysis.stack_id,
        summary=summary,
        concepts=[_concept_out(score, analysis.stack_id) for score in analysis.scores],
    )


def _concept_out(score: ConceptScore, stack_id: str) -> ConceptResultOut:
    bridge = concepts.get_bridge(score.concept_code)
    anchor = concepts.anchor_for(score.concept_code, stack_id)
    return ConceptResultOut(
        code=score.concept_code,
        title=score.title,
        domain=score.domain,
        track=cast(ConceptTrack, score.track or "foundations"),
        effort_minutes=score.effort_minutes,
        status=score.status,
        confidence=score.confidence,
        score=score.score,
        rationale=score.rationale,
        source_skill=score.source_skill,
        prerequisites=score.prerequisites,
        overridden=score.overridden,
        excluded=score.excluded,
        start_maturity=score.start_maturity,
        target_maturity=score.target_maturity,
        current_maturity=score.current_maturity,
        gap=round(score.target_maturity - score.start_maturity, 1),
        progress=round(
            scoring.progress_for(
                score.start_maturity, score.current_maturity, score.target_maturity
            ),
            3,
        ),
        idea=bridge.idea if bridge else "",
        anchor_label=anchor[0] if anchor else None,
    )


def _score_or_404(analysis: Analysis, concept_code: str) -> ConceptScore:
    score = next((row for row in analysis.scores if row.concept_code == concept_code), None)
    if score is None:
        raise ConceptNotFound(concept_code)
    return score


def _apply_summary(analysis: Analysis, summary: AnalysisSummaryOut) -> None:
    analysis.skipped = summary.skipped
    analysis.brushup = summary.brushup
    analysis.learn = summary.learn
    analysis.excluded = summary.excluded
    analysis.estimated_minutes = summary.estimated_minutes
    analysis.total_minutes = summary.total_minutes
