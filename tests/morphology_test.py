"""Exercise morphology creation and validation through the struct engine."""

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest
from frozendict import frozendict

from kayino.models import (
    DuplicateStructError,
    FstCompilationError,
    StructNotFoundError,
)
from kayino.morphology.models import (
    Feature,
    SimpleFeatureMarker,
    MarkerStep,
    MultiFeatureMarker,
    Prefix,
    PrincipalPart,
    Rule,
    Stage,
    Suffix,
    Suppletion,
)
from kayino.phonology.models import Rewrite, Token
from kayino.project import ProjectState
from kayino.structs.engine import add
from kayino.structs.query import get_collection

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "morphology_markers.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]
_STEP_TYPES = {
    "prefix": Prefix,
    "suffix": Suffix,
    "rule": Rule,
    "suppletion": Suppletion,
    "principal_part": PrincipalPart,
}
_STAGE = "affixation"
_PRINCIPAL_STAGE = "principal_part_selection"


def _state_with_tokens(tokens: Iterable[str]) -> ProjectState:
    """Build the token inventory used to compile marker payloads."""
    state = ProjectState()
    for token in tokens:
        _, state = add(
            Token,
            {"string": token},
            state,
        )
    return state


@pytest.fixture
def marker_state() -> ProjectState:
    """Provide registered stages, tokens, and rewrite names for valid marker references."""
    _, state = add(
        Stage,
        {"name": _STAGE},
        _state_with_tokens(
            (
                "a",
                "b",
            )
        ),
    )
    for name, mapping in (
        (
            "forward",
            {"a": "b"},
        ),
        (
            "reverse",
            {"b": "a"},
        ),
    ):
        _, state = add(
            Rewrite,
            {
                "name": name,
                "mapping": mapping,
            },
            state,
        )
    _, state = add(
        Stage,
        {"name": _PRINCIPAL_STAGE},
        state,
    )
    return state


def _add_step(
    state: ProjectState,
    kind: str,
    name: str,
    value: str | tuple[str, ...],
) -> tuple[MarkerStep, ProjectState]:
    """Create a marker in the stage valid for its concrete type."""
    return add(
        _STEP_TYPES[kind],
        {
            "name": name,
            "value": value,
            "stage": _PRINCIPAL_STAGE if kind == "principal_part" else _STAGE,
        },
        state,
    )


def _feature_fields(features: dict[str, str]) -> dict[str, Any]:
    """Use the public fields for one feature pair or a bundle of pairs."""
    if len(features) == 1:
        ((name, value),) = features.items()
        return {
            "feature_name": name,
            "feature_value": value,
        }
    return {"feature_values": frozendict(features)}


def test_features_preserve_order_and_complete_values() -> None:
    """Adding a feature appends its name and supplied values in order."""
    first = Feature(
        name="number",
        values=(
            "singular",
            "plural",
        ),
    )
    second = Feature(
        name="tense",
        values=(
            "past",
            "present",
            "future",
        ),
    )
    _, state = add(
        Feature,
        {
            "name": first.name,
            "values": first.values,
        },
        ProjectState(),
    )
    _, state = add(
        Feature,
        {
            "name": second.name,
            "values": second.values,
        },
        state,
    )
    assert get_collection(
        state,
        Feature,
    ) == (
        first,
        second,
    )


def test_feature_names_are_unique_and_case_sensitive() -> None:
    """Reject reuse with different values and preserve a case-only variant."""
    first, state = add(
        Feature,
        {
            "name": "number",
            "values": ("plural",),
        },
        ProjectState(),
    )
    with pytest.raises(DuplicateStructError):
        add(
            Feature,
            {
                "name": "number",
                "values": ("dual",),
            },
            state,
        )
    assert get_collection(
        state,
        Feature,
    ) == (first,)

    second, state = add(
        Feature,
        {
            "name": "Number",
            "values": ("dual",),
        },
        state,
    )
    assert get_collection(
        state,
        Feature,
    ) == (
        first,
        second,
    )


@pytest.mark.parametrize(
    "case",
    [row for row in _CASES if row["group"] == "step-names"],
    ids=lambda case: case["id"],
)
def test_marker_step_names_share_one_namespace(
    case: dict[str, Any],
    marker_state: ProjectState,
) -> None:
    """Check uniqueness across concrete step types and preserve letter case."""
    first_value = ("forward",) if case["first"] == "rule" else "a"
    second_value = ("reverse",) if case["second"] == "rule" else "b"
    first, state = _add_step(
        marker_state,
        case["first"],
        "shared",
        first_value,
    )
    if case["duplicate"]:
        with pytest.raises(DuplicateStructError):
            _add_step(
                state,
                case["second"],
                case["second_name"],
                second_value,
            )
        assert get_collection(
            state,
            MarkerStep,
        ) == (first,)
    else:
        second, updated = _add_step(
            state,
            case["second"],
            case["second_name"],
            second_value,
        )
        assert get_collection(
            updated,
            MarkerStep,
        ) == (
            first,
            second,
        )


@pytest.mark.parametrize(
    "target",
    [row for row in _CASES if row["group"] == "payload-type"],
    ids=lambda case: case["id"],
)
@pytest.mark.parametrize(
    "payload",
    [row for row in _CASES if row["group"] == "payload-expression"],
    ids=lambda case: case["id"],
)
def test_marker_step_payload_follows_pattern_compilation(
    target: dict[str, Any],
    payload: dict[str, Any],
    marker_state: ProjectState,
) -> None:FstCompilationError
    """Validate a concrete marker's expression in the project inventory."""
    value = payload["expression"]

    if payload["valid"]:
        step, state = _add_step(
            marker_state,
            target["kind"],
            "compiled",
            value,
        )
        assert get_collection(
            state,
            MarkerStep,
        ) == (step,)
    else:
        with pytest.raises(FsaCompilationError):
            _add_step(
                marker_state,
                target["kind"],
                "invalid",
                value,
            )
        assert (
            get_collection(
                marker_state,
                MarkerStep,
            )
            == ()
        )


@pytest.mark.parametrize(
    "case",
    [row for row in _CASES if row["group"] == "feature-validation"],
    ids=lambda case: case["id"],
)
def test_feature_marker_validates_pairs_and_step_references(
    case: dict[str, Any],
    marker_state: ProjectState,
) -> None:
    """Check declared pairs and references before publishing the new marker."""
    _, state = add(
        Feature,
        {
            "name": "number",
            "values": (
                "singular",
                "plural",
            ),
        },
        marker_state,
    )
    _, state = add(
        Feature,
        {
            "name": "tense",
            "values": (
                "past",
                "present",
            ),
        },
        state,
    )
    _, state = _add_step(
        state,
        "prefix",
        "present",
        "a",
    )

    marker_type = SimpleFeatureMarker if case["kind"] == "single" else MultiFeatureMarker
    valid_features = {"number": "singular"}
    if marker_type is MultiFeatureMarker:
        valid_features["tense"] = "present"
    baseline, state = add(
        marker_type,
        {
            "name": "baseline",
            "marker_names": ("present",),
            **_feature_fields(valid_features),
        },
        state,
    )
    fields = {
        "name": "candidate",
        "marker_names": tuple(case["marker_names"]),
        **_feature_fields(case["features"]),
    }

    if case["result"] == "accepted":
        marker, state = add(
            marker_type,
            fields,
            state,
        )
        assert marker == marker_type(**fields)
        assert get_collection(
            state,
            marker_type,
        ) == (
            baseline,
            marker,
        )
        return

    # Only missing step references have a specified exception class.
    error_type = StructNotFoundError if case["result"] == "missing-step" else Exception
    with pytest.raises(error_type):
        add(
            marker_type,
            fields,
            state,
        )
    assert get_collection(
        state,
        marker_type,
    ) == (baseline,)
