"""Gap analysis endpoints: create, read and override a concept verdict."""

from fastapi import APIRouter, HTTPException

from app.api.deps import DbSession
from app.models.analysis import (
    AnalysisCreate,
    AnalysisOut,
    ConceptCheckAnswer,
    ConceptCheckAnswerOut,
    ConceptCheckOut,
    ConceptPatch,
    ConceptProgress,
)
from app.services import analyses, profiles

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


@router.post(
    "",
    response_model=AnalysisOut,
    status_code=201,
    summary="Run a gap analysis for a profile",
)
def create_analysis(payload: AnalysisCreate, db: DbSession) -> AnalysisOut:
    profile = profiles.get_profile(db, payload.profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Profile {payload.profile_id} not found")

    analysis = analyses.create_analysis(db, profile, payload.stack_id)
    return analyses.to_out(analysis)


@router.get(
    "/{analysis_id}",
    response_model=AnalysisOut,
    summary="Read an analysis",
)
def get_analysis(analysis_id: int, db: DbSession) -> AnalysisOut:
    analysis = analyses.get_analysis(db, analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found")

    return analyses.to_out(analysis)


@router.patch(
    "/{analysis_id}/concepts/{concept_code}",
    response_model=AnalysisOut,
    summary="Override a verdict or exclude a concept",
)
def patch_concept(
    analysis_id: int,
    concept_code: str,
    payload: ConceptPatch,
    db: DbSession,
) -> AnalysisOut:
    if payload.status is None and payload.excluded is None:
        raise HTTPException(status_code=422, detail="Provide status or excluded")

    try:
        analysis = analyses.patch_concept(db, analysis_id, concept_code, payload)
    except analyses.AnalysisNotFound as exc:
        raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found") from exc
    except analyses.ConceptNotFound as exc:
        raise HTTPException(status_code=404, detail=f"Concept {concept_code} not found") from exc

    return analyses.to_out(analysis)


@router.post(
    "/{analysis_id}/concepts/{concept_code}/check",
    response_model=ConceptCheckOut,
    status_code=201,
    summary="Create a lesson check; passing it unlocks forward progress",
)
def create_concept_check(
    analysis_id: int,
    concept_code: str,
    db: DbSession,
) -> ConceptCheckOut:
    try:
        check = analyses.create_concept_check(db, analysis_id, concept_code)
    except analyses.AnalysisNotFound as exc:
        raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found") from exc
    except analyses.ConceptNotFound as exc:
        raise HTTPException(status_code=404, detail=f"Concept {concept_code} not found") from exc

    return analyses.check_out(check)


@router.post(
    "/{analysis_id}/concepts/{concept_code}/check/{check_id}/answer",
    response_model=ConceptCheckAnswerOut,
    summary="Answer a lesson check",
)
def answer_concept_check(
    analysis_id: int,
    concept_code: str,
    check_id: str,
    payload: ConceptCheckAnswer,
    db: DbSession,
) -> ConceptCheckAnswerOut:
    try:
        return analyses.answer_concept_check(
            db, analysis_id, concept_code, check_id, payload.answer_index
        )
    except analyses.CheckNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail="That check no longer exists. Request a new one.",
        ) from exc


@router.post(
    "/{analysis_id}/concepts/{concept_code}/progress",
    response_model=AnalysisOut,
    summary="Advance (with a passed check) or rewind a concept's maturity",
)
def advance_concept(
    analysis_id: int,
    concept_code: str,
    payload: ConceptProgress,
    db: DbSession,
) -> AnalysisOut:
    try:
        analysis = analyses.advance_concept(
            db,
            analysis_id,
            concept_code,
            payload.delta,
            check_id=payload.check_id,
            answer_index=payload.answer_index,
        )
    except analyses.AnalysisNotFound as exc:
        raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found") from exc
    except analyses.ConceptNotFound as exc:
        raise HTTPException(status_code=404, detail=f"Concept {concept_code} not found") from exc
    except analyses.CheckRequired as exc:
        raise HTTPException(
            status_code=422,
            detail="Pass the lesson check before moving progress forward.",
        ) from exc
    except analyses.CheckNotFound as exc:
        raise HTTPException(
            status_code=422,
            detail="That check has expired. Request a new check and try again.",
        ) from exc
    except analyses.CheckFailed as exc:
        raise HTTPException(
            status_code=422,
            detail="That answer is not correct. Pass the check to move forward.",
        ) from exc

    return analyses.to_out(analysis)
