"""Apply stored marker steps and feature markers to words in a project."""

import json
from pathlib import Path
from typing import Any

import pytest
from cattrs import structure

from kayino.morphology.core import compile_marker, compile_markerstep
from kayino.phonology.acceptor import apply_fst_array
from kayino.project import ProjectState

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "morphology_application.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=lambda case: case["id"],
)
def test_morphology_application(case: dict[str, Any]) -> None:
    """Compile the stored marker and compare each transduced word in order."""
    state = structure(
        case["project"],
        ProjectState,
    )
    (marker,) = getattr(
        state.morphology,
        case["collection"],
    )
    compile_marker_fn = (
        compile_markerstep if case["collection"] == "markerstep" else compile_marker
    )
    compiled = compile_marker_fn(
        marker,
        state,
    )
    actual = [
        apply_fst_array(
            word,
            compiled,
            state.phonology,
        ).string()
        for word in case["inputs"]
    ]
    assert actual == case["expected"]
