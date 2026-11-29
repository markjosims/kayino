"""Verify command captures through the public REPL grammar."""

import json
from pathlib import Path

import pytest

from kayino.models import Arguments
from kayino.repl.grammar import create_grammar, parse_command

COMMAND_FILE = Path(__file__).parent / "test_cases" / "command_tests.jsonl"
COMMANDS = [json.loads(line) for line in COMMAND_FILE.read_text().splitlines()]


@pytest.mark.parametrize(
    "case",
    COMMANDS,
    ids=[case["id"] for case in COMMANDS],
)
def test_command_captures(case: Arguments) -> None:
    """Parse command metadata, including each domain's capture conversions."""
    grammar = create_grammar()
    assert (
        parse_command(
            case["user_input"],
            grammar,
        )
        == case["expected_kwargs"]
    )
