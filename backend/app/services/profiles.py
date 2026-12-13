"""Create and read skill profiles."""

from sqlalchemy.orm import Session

from app.models.db import Profile, ProfileSkill
from app.models.profile import ProfileCreate, ProfileSkillCreate
from app.models.skill import Skill
from app.services import catalog, concepts


class UnknownSkillError(ValueError):
    """Raised when a client sends a catalog id that does not exist."""

    def __init__(self, skill_id: int) -> None:
        self.skill_id = skill_id
        super().__init__(f"Unknown skill id: {skill_id}")


class UnknownStackError(ValueError):
    """Raised when a client sends a background that is not supported."""

    def __init__(self, stack_id: str) -> None:
        self.stack_id = stack_id
        super().__init__(f"Unknown background: {stack_id}")


def create_profile(db: Session, payload: ProfileCreate) -> Profile:
    stack = concepts.get_stack(payload.stack_id)
    if stack is None:
        raise UnknownStackError(payload.stack_id)

    profile = Profile(
        name=payload.name.strip(),
        goal_id=payload.goal_id,
        goal_title=payload.goal_title.strip(),
        goal_detail=payload.goal_detail.strip(),
        stack_id=stack.id,
        from_zero=payload.from_zero,
        notes=payload.notes.strip(),
    )

    seen: set[int] = set()
    for item in payload.skills:
        skill = _resolve_skill(item) if item.skill_id is not None else None
        if skill is not None:
            if skill.id in seen:
                continue
            seen.add(skill.id)

        profile.skills.append(
            ProfileSkill(
                skill_id=skill.id if skill else None,
                name=skill.name if skill else item.name.strip(),
                level=item.level,
                source="catalog" if skill else "free_text",
            )
        )

    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def get_profile(db: Session, profile_id: int) -> Profile | None:
    return db.get(Profile, profile_id)


def _resolve_skill(item: ProfileSkillCreate) -> Skill:
    skill_id = item.skill_id
    if skill_id is None:
        raise ValueError("Cannot resolve a skill without an id")
    skill = catalog.get_skill(skill_id)
    if skill is None:
        raise UnknownSkillError(skill_id)
    return skill
