"""Exercise the command metadata through REPL grammar and registry operations."""

import json
from pathlib import Path
from typing import Any

import pytest
from prompt_toolkit.formatted_text import fragment_list_to_text

from kayino.models import FsaCompilationError
from kayino.phonology.models import MappingNorm, Pattern, Token
from kayino.project import ProjectState
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar
from kayino.structs.engine import add, update
from kayino.structs.query import get_collection, get_structs

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "registry_commands.jsonl")
    .read_text()
    .splitlines()
]


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=[case["id"] for case in _CASES],
)
def test_registry_command(case: dict[str, Any]) -> None:
    """Check the command output and resulting collection, including rejection."""
    grammar = create_grammar()
    state = ProjectState()
    for command in case["setup"]:
        response, candidate = repl_turn(
            command,
            state,
            grammar,
        )
        assert candidate is not state, response
        state = candidate
    response, candidate = repl_turn(
        case["command"],
        state,
        grammar,
    )
    output = (
        response
        if isinstance(
            response,
            str,
        )
        else fragment_list_to_text(response)
    )
    for expected in case["contains"]:
        assert expected in output
    if case.get("unchanged"):
        assert candidate is state
    if name := case.get("collection"):
        registry = candidate.corpus if name == "textrecord" else candidate.phonology
        values = [
            getattr(
                item,
                case["field"],
            )
            for item in get_structs(
                name,
                registry,
            )
            if name != "normstep"
            or isinstance(
                item,
                MappingNorm,
            )
        ]
        assert json.loads(json.dumps(values)) == case["values"]


def test_rejected_pattern_update_leaves_existing_pattern_valid() -> None:
    """Reject a cyclic update before publishing a replacement pattern."""
    _, state = add(
        Token,
        {"string": "a"},
        ProjectState(),
    )
    pattern, state = add(
        Pattern,
        {"string": "<A>", "value": "a"},
        state,
    )
    with pytest.raises(FsaCompilationError):
        update(
            pattern,
            {"value": "<A>"},
            state,
        )
    assert get_collection(
        state,
        Pattern,
    ) == (pattern,)
