"""Load and validate the bundled concept graph, transfer rules, bridges and stacks."""

import json
from functools import lru_cache
from pathlib import Path

from app.config import get_settings
from app.models.concept import (
    AnchorOut,
    Bridge,
    Concept,
    ConceptBridgeOut,
    Stack,
    TransferRule,
)
from app.services import catalog


class ConceptError(RuntimeError):
    """Raised when the concept data is missing, malformed or inconsistent."""


@lru_cache(maxsize=1)
def load_concepts() -> tuple[Concept, ...]:
    raw = _read_list(get_settings().concepts_path)
    concepts = tuple(Concept.model_validate(item) for item in raw)
    _validate_concepts(concepts)
    return concepts


@lru_cache(maxsize=1)
def load_rules() -> tuple[TransferRule, ...]:
    raw = _read_list(get_settings().transfer_rules_path)
    rules = tuple(TransferRule.model_validate(item) for item in raw)
    _validate_rules(rules)
    return rules


@lru_cache(maxsize=1)
def load_stacks() -> tuple[Stack, ...]:
    raw = _read_list(get_settings().stacks_path)
    stacks = tuple(Stack.model_validate(item) for item in raw)
    if not stacks:
        raise ConceptError("stacks.json must contain at least one stack")
    seen: set[str] = set()
    for stack in stacks:
        if stack.id in seen:
            raise ConceptError(f"Duplicate stack id: {stack.id}")
        seen.add(stack.id)
    return stacks


@lru_cache(maxsize=1)
def load_bridges() -> tuple[Bridge, ...]:
    raw = _read_list(get_settings().bridges_path)
    bridges = tuple(Bridge.model_validate(item) for item in raw)
    _validate_bridges(bridges)
    return bridges


def concept_index() -> dict[str, Concept]:
    """Return concepts keyed by code."""
    return {concept.code: concept for concept in load_concepts()}


def stack_index() -> dict[str, Stack]:
    return {stack.id: stack for stack in load_stacks()}


def bridge_index() -> dict[str, Bridge]:
    return {bridge.code: bridge for bridge in load_bridges()}


def get_bridge(concept_code: str) -> Bridge | None:
    return bridge_index().get(concept_code)


def get_stack(stack_id: str | None) -> Stack | None:
    if stack_id is None:
        return load_stacks()[0]
    return stack_index().get(stack_id)


def default_stack_id() -> str:
    return load_stacks()[0].id


def anchor_for(concept_code: str, stack_id: str | None) -> tuple[str, str] | None:
    """Return (label, note) for the chosen background's anchor, if any."""
    bridge = get_bridge(concept_code)
    if bridge is None:
        return None
    anchor = bridge.anchors.get(stack_id or "")
    if anchor is None:
        return None
    return anchor.label, anchor.note


def to_bridge_out(concept_code: str, stack_id: str) -> ConceptBridgeOut | None:
    """Assemble the full bridge payload for one concept and background."""
    bridge = get_bridge(concept_code)
    if bridge is None:
        return None
    concept = concept_index().get(concept_code)
    if concept is None:
        return None

    anchors = [
        AnchorOut(
            stack_id=anchor_stack,
            label=anchor.label,
            snippet=anchor.snippet,
            note=anchor.note,
        )
        for anchor_stack, anchor in bridge.anchors.items()
    ]
    selected = next((item for item in anchors if item.stack_id == stack_id), None)
    return ConceptBridgeOut(
        code=bridge.code,
        title=concept.title,
        domain=concept.domain,
        idea=bridge.idea,
        boundary=bridge.boundary,
        plain=bridge.plain,
        anchor=selected,
        anchors=anchors,
    )


def list_bridge_out(stack_id: str) -> list[ConceptBridgeOut]:
    items = [to_bridge_out(concept.code, stack_id) for concept in load_concepts()]
    return [item for item in items if item is not None]



def _read_list(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        raise ConceptError(f"Concept data not found: {path}")

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConceptError(f"Concept data is not valid JSON: {path}") from exc

    if not isinstance(payload, list):
        raise ConceptError(f"Concept data must be a JSON array: {path}")

    return payload


def _validate_concepts(concepts: tuple[Concept, ...]) -> None:
    codes = {concept.code for concept in concepts}
    if len(codes) != len(concepts):
        raise ConceptError("Duplicate concept codes in concepts.json")

    for concept in concepts:
        missing = [code for code in concept.prerequisites if code not in codes]
        if missing:
            raise ConceptError(f"{concept.code} has unknown prerequisites: {missing}")
        if concept.code in concept.prerequisites:
            raise ConceptError(f"{concept.code} cannot depend on itself")


def _validate_rules(rules: tuple[TransferRule, ...]) -> None:
    concept_codes = {concept.code for concept in load_concepts()}
    skill_ids = {skill.id for skill in catalog.get_catalog()}

    for rule in rules:
        if rule.concept_code not in concept_codes:
            raise ConceptError(f"Rule references unknown concept: {rule.concept_code}")

        unknown = [skill_id for skill_id in rule.source_skill_ids if skill_id not in skill_ids]
        if unknown:
            raise ConceptError(f"Rule for {rule.concept_code} references unknown skills: {unknown}")


def _validate_bridges(bridges: tuple[Bridge, ...]) -> None:
    concept_codes = {concept.code for concept in load_concepts()}
    stack_ids = {stack.id for stack in load_stacks()}
    seen: set[str] = set()

    for bridge in bridges:
        if bridge.code in seen:
            raise ConceptError(f"Duplicate bridge for concept: {bridge.code}")
        seen.add(bridge.code)
        if bridge.code not in concept_codes:
            raise ConceptError(f"Bridge references unknown concept: {bridge.code}")
        unknown = [stack for stack in bridge.anchors if stack not in stack_ids]
        if unknown:
            raise ConceptError(f"Bridge {bridge.code} references unknown stacks: {unknown}")

    missing = concept_codes - seen
    if missing:
        raise ConceptError(f"Missing bridges for concepts: {sorted(missing)}")
