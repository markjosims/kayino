"""Exercise optional field metadata through the REPL grammar."""

import json
from pathlib import Path
from typing import Annotated, Any

import pytest
from attrs import frozen
from cattrs import structure

from kayino.repl import grammar
from kayino.repl.captures import (
    Capture,
    OptionalCapture,
    index_regex,
    pattern_string_cap,
    word_cap,
)
from kayino.structs.declarations import collect_structs, struct_options


@struct_options(
    add=(
        "prefix",
        "name",
        "count",
    ),
    remove=("count",),
)
@frozen
class Entry:
    """A command model with defaults on both sides of a required argument."""

    name: Annotated[str, word_cap]
    prefix: Annotated[
        str | None,
        pattern_string_cap,
    ] = None
    count: Annotated[
        int,
        Capture(
            index_regex,
            convert=int,
        ),
        OptionalCapture(),
    ] = 1


CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "optional_capture_tests.jsonl")
    .read_text()
    .splitlines()
]


@pytest.mark.parametrize(
    "case",
    CASES,
    ids=[case["id"] for case in CASES],
)
def test_optional_capture(
    case: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Check inferred and explicit optional captures through parsing and defaults."""
    (meta,) = collect_structs(
        (Entry,),
        apply_handlers={},
        checks={},
        field_checks={},
    )
    monkeypatch.setattr(
        grammar,
        "_ENTRIES",
        tuple((key, command, meta) for key, command in meta.commands.items()),
    )
    result = grammar.parse_command(
        case["command"],
        grammar.create_grammar(),
    )
    if case["fields"] is None:
        assert result is None
        return

    assert result is not None
    verb = result.pop("verb")
    assert result.pop("struct") == "entry"
    assert result == case["fields"]
    if verb == "add":
        assert structure(
            result,
            Entry,
        ) == Entry(**case["fields"])
