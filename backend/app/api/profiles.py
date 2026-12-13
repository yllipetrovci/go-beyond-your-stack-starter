"""Profile endpoints: create and read."""

from fastapi import APIRouter, HTTPException

from app.api.deps import DbSession
from app.models.profile import ProfileCreate, ProfileOut
from app.services import profiles

router = APIRouter(prefix="/api/profiles", tags=["profiles"])


@router.post(
    "",
    response_model=ProfileOut,
    status_code=201,
    summary="Create a profile with a goal and known skills",
)
def create_profile(payload: ProfileCreate, db: DbSession) -> ProfileOut:
    try:
        profile = profiles.create_profile(db, payload)
    except profiles.UnknownSkillError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown skill id: {exc.skill_id}",
        ) from exc
    except profiles.UnknownStackError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown background: {exc.stack_id}",
        ) from exc

    return ProfileOut.model_validate(profile)


@router.get(
    "/{profile_id}",
    response_model=ProfileOut,
    summary="Read a profile",
)
def get_profile(profile_id: int, db: DbSession) -> ProfileOut:
    profile = profiles.get_profile(db, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Profile {profile_id} not found")

    return ProfileOut.model_validate(profile)
