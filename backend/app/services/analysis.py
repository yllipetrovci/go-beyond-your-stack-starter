"""Pure scoring: turn a profile's skills into maturity gaps and verdicts.

The model deliberately stays deterministic. An existing skill transfers a
fraction of its maturity onto a concept; the gap between that starting point and
the concept's target is what the learner still has to climb. The skip /
brush-up / learn verdicts are simply views over that gap.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from app.models.analysis import AnalysisSummaryOut, ConceptStatus, Confidence
from app.models.concept import Concept, TransferRule
from app.models.db import ConceptScore, ProfileSkill

# How much a rule transfers at full skill confidence.
STRENGTH_SCORE = {"high": 1.0, "medium": 0.65, "low": 0.3}

# A skill at level 1 contributes little; at level 4+ it is close to full transfer.
LEVEL_FACTOR = {1: 0.2, 2: 0.4, 3: 0.7, 4: 0.9, 5: 1.0}

BRUSHUP_TIME_FACTOR = 0.5
MATURITY_MAX = 5.0


@dataclass(frozen=True)
class ConceptVerdict:
    concept: Concept
    status: ConceptStatus
    confidence: Confidence | None
    score: float
    rationale: str
    source_skill: str | None
    start_maturity: float
    target_maturity: float
    current_maturity: float


def maturity_start(score: float, target: float) -> float:
    """Map a 0..1 transfer score onto a starting maturity, never above target."""
    bounded = max(0.0, min(1.0, score))
    return float(max(0.0, min(target, round(bounded * target))))


def band_for(start: float, target: float) -> ConceptStatus:
    """Derive the familiar verdict from the maturity gap."""
    gap = target - start
    if gap <= 0:
        return "skip"
    if gap <= 1:
        return "brushup"
    return "learn"


def progress_for(start: float, current: float, target: float) -> float:
    """How far a concept has climbed from its start toward its target (0..1)."""
    if target <= start:
        return 1.0
    return max(0.0, min(1.0, (current - start) / (target - start)))


def score_concepts(
    skills: Iterable[ProfileSkill],
    concepts: Iterable[Concept],
    rules: Iterable[TransferRule],
    from_zero: bool,
) -> list[ConceptVerdict]:
    """Evaluate every concept against the skills the user already has."""
    if from_zero:
        return [
            ConceptVerdict(
                concept=concept,
                status="learn",
                confidence=None,
                score=0.0,
                rationale="Starting from zero by choice.",
                source_skill=None,
                start_maturity=0.0,
                target_maturity=concept.target_maturity,
                current_maturity=0.0,
            )
            for concept in concepts
        ]

    skills_by_id = {skill.skill_id: skill for skill in skills if skill.skill_id is not None}
    return [evaluate(concept, skills_by_id, rules) for concept in concepts]


def evaluate(
    concept: Concept,
    skills_by_id: dict[int, ProfileSkill],
    rules: Iterable[TransferRule],
) -> ConceptVerdict:
    """Pick the strongest matching rule for one concept."""
    best: tuple[float, TransferRule, ProfileSkill] | None = None

    for rule in rules:
        if rule.concept_code != concept.code:
            continue
        for skill_id in rule.source_skill_ids:
            skill = skills_by_id.get(skill_id)
            if skill is None:
                continue
            score = STRENGTH_SCORE[rule.strength] * LEVEL_FACTOR.get(skill.level, 0.0)
            if best is None or score > best[0]:
                best = (score, rule, skill)

    target = concept.target_maturity
    if best is None:
        return ConceptVerdict(
            concept=concept,
            status="learn",
            confidence=None,
            score=0.0,
            rationale="No close match in your profile yet.",
            source_skill=None,
            start_maturity=0.0,
            target_maturity=target,
            current_maturity=0.0,
        )

    score, rule, skill = best
    start = maturity_start(score, target)
    rationale = f"{rule.analogy} From {skill.name}, level {skill.level}."
    return ConceptVerdict(
        concept=concept,
        status=band_for(start, target),
        confidence=rule.strength,
        score=round(score, 2),
        rationale=rationale,
        source_skill=skill.name,
        start_maturity=start,
        target_maturity=target,
        current_maturity=start,
    )


def estimate_minutes(status: str, effort_minutes: int, excluded: bool) -> int:
    """Brush-up costs half the full effort; skipped and excluded cost nothing."""
    if excluded or status == "skip":
        return 0
    if status == "brushup":
        return round(effort_minutes * BRUSHUP_TIME_FACTOR)
    return effort_minutes


def summarize(scores: Iterable[ConceptScore]) -> AnalysisSummaryOut:
    rows = list(scores)
    visible = [row for row in rows if not row.excluded]
    estimated = sum(estimate_minutes(row.status, row.effort_minutes, row.excluded) for row in rows)
    total = sum(row.effort_minutes for row in rows)

    weight = sum(row.effort_minutes for row in visible) or 1
    start = sum(row.start_maturity * row.effort_minutes for row in visible) / weight
    current = sum(row.current_maturity * row.effort_minutes for row in visible) / weight
    target = sum(row.target_maturity * row.effort_minutes for row in visible) / weight
    progress = (
        sum(
            progress_for(row.start_maturity, row.current_maturity, row.target_maturity)
            * row.effort_minutes
            for row in visible
        )
        / weight
    )
    remaining = sum(
        estimate_minutes(row.status, row.effort_minutes, row.excluded)
        * (1 - progress_for(row.start_maturity, row.current_maturity, row.target_maturity))
        for row in visible
    )

    return AnalysisSummaryOut(
        total_concepts=len(rows),
        skipped=sum(1 for row in visible if row.status == "skip"),
        brushup=sum(1 for row in visible if row.status == "brushup"),
        learn=sum(1 for row in visible if row.status == "learn"),
        excluded=len(rows) - len(visible),
        estimated_minutes=estimated,
        total_minutes=total,
        minutes_saved=max(total - estimated, 0),
        start_maturity=round(start, 1),
        current_maturity=round(current, 1),
        target_maturity=round(target, 1),
        progress_pct=round(progress * 100, 1),
        remaining_minutes=round(remaining),
    )
