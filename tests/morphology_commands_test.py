"""Check feature storage and duplicate validation through the REPL."""

import json
from pathlib import Path
from typing import Any

import pytest
from prompt_toolkit.formatted_text import fragment_list_to_text

from kayino.morphology.models import Feature
from kayino.project import ProjectState
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar
from kayino.structs.query import get_collection

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "morphology_commands.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=lambda case: case["id"],
)
def test_feature_command(case: dict[str, Any]) -> None:
    """Check command output, stored features, and atomic rejection."""
    grammar = create_grammar()
    state = ProjectState()
    for command in case["setup"]:
        _, next_state = repl_turn(
            command,
            state,
            grammar,
        )
        assert next_state != state, command
        state = next_state

    response, next_state = repl_turn(
        case["command"],
        state,
        grammar,
    )
    message = response if isinstance(response, str) else fragment_list_to_text(response)
    for expected in case["contains"]:
        assert expected in message

    if case.get("unchanged"):
        assert next_state == state

    assert get_collection(
        next_state,
        Feature,
    ) == tuple(
        Feature(
            name=name,
            values=tuple(values),
        )
        for name, values in case["features"]
    )
