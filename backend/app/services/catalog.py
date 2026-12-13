"""Read-only access to the skill catalog.

The catalog is a flat list of skills with an optional parent, so the same
functions answer "all skills", "children of X", and "search by name".
"""

import json
from functools import lru_cache
from pathlib import Path

from app.config import get_settings
from app.models.skill import Skill


class CatalogError(RuntimeError):
    """Raised when skills.json is missing or malformed."""


@lru_cache(maxsize=1)
def _read_catalog(path: str) -> tuple[Skill, ...]:
    file = Path(path)
    if not file.is_file():
        raise CatalogError(f"Skills catalog not found: {file}")

    try:
        payload = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CatalogError(f"Skills catalog is not valid JSON: {file}") from exc

    return tuple(Skill.model_validate(item) for item in payload)


def get_catalog() -> tuple[Skill, ...]:
    """Return the full catalog, cached for the process lifetime."""
    return _read_catalog(str(get_settings().skills_path))


def find_skills(parent_id: int | None = None, text: str | None = None) -> list[Skill]:
    """Filter by parent id and/or a case-insensitive name fragment."""
    needle = text.casefold() if text else None
    return [
        skill
        for skill in get_catalog()
        if _matches_parent(skill, parent_id) and _matches_text(skill, needle)
    ]


def root_skills() -> list[Skill]:
    """Return skills without a parent."""
    return [skill for skill in get_catalog() if skill.parent_id is None]


def get_skill(skill_id: int) -> Skill | None:
    """Return one skill, or None when the id is unknown."""
    return next((skill for skill in get_catalog() if skill.id == skill_id), None)


def _matches_parent(skill: Skill, parent_id: int | None) -> bool:
    return parent_id is None or skill.parent_id == parent_id


def _matches_text(skill: Skill, needle: str | None) -> bool:
    return needle is None or needle in skill.name.casefold()
