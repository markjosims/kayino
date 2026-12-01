"""Exercise the dot operator at the FSA, intersection, and REPL layers."""

import json
from pathlib import Path
from typing import Any

import pynini
import pytest

from kayino.corpus.models import Corpus, Text
from kayino.phonology.acceptor import fsa, fsm_strings
from kayino.phonology.core import intersect_pattern
from kayino.phonology.models import NormalizationSpec, Pattern, Phonology, Token
from kayino.project import ProjectState
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "wildcard_tests.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


@pytest.mark.parametrize(
    "case",
    [case for case in _CASES if case["layer"] == "fsa"],
    ids=lambda case: case["id"],
)
def test_dot_fsa_language(case: dict[str, Any]) -> None:
    """Check each finite candidate in the same label mode as the expression."""
    inventory = case.get("inventory")
    registry = (
        None
        if inventory is None
        else Phonology(symbol=tuple(Token(string) for string in inventory))
    )
    use_symbol_table = case["use_symbol_table"]
    pattern = fsa(
        case["pattern"],
        registry=registry,
        use_symbol_table=use_symbol_table,
    )
    actual = []
    for candidate in case["candidates"]:
        candidate_fsa = fsa(
            candidate,
            registry=registry,
            use_symbol_table=use_symbol_table,
        )

        composed = pattern @ candidate_fsa
        pattern_out = fsm_strings(
            pattern,
            registry=registry,
            use_symbol_table=use_symbol_table,
        )
        candidate_out = fsm_strings(
            candidate,
            registry=registry,
            use_symbol_table=use_symbol_table,
        )
        if composed.start() != pynini.NO_STATE_ID:
            actual.append(candidate)
            if candidate not in case["expected"]:
                breakpoint()
        elif candidate in case["expected"]:
            breakpoint()
    assert actual == case["expected"]


@pytest.mark.parametrize(
    "case",
    [case for case in _CASES if case["layer"] == "intersection"],
    ids=lambda case: case["id"],
)
def test_dot_pattern_intersection(case: dict[str, Any]) -> None:
    """Verify all surviving alternatives without assuming path order."""
    registry = Phonology(symbol=tuple(Token(string) for string in case["inventory"]))
    result = intersect_pattern(
        target=case["target"],
        pattern=case["pattern"],
        registry=registry,
    )
    assert sorted(result) == sorted(case["expected"])


@pytest.mark.parametrize(
    "case",
    [case for case in _CASES if case["layer"] == "filter"],
    ids=lambda case: case["id"],
)
def test_filter_with_named_pattern(case: dict[str, Any]) -> None:
    """Run filter through the REPL with a target or an active corpus spec."""
    spec = NormalizationSpec(name="identity")
    state = ProjectState(
        phonology=Phonology(
            symbol=(
                *(Token(string) for string in case["inventory"]),
                Pattern(
                    string="<Any>",
                    value=case["pattern"],
                ),
            ),
            normalizationspec=(spec,),
        ),
        corpus=Corpus(text=tuple(Text(string) for string in case.get("texts", ()))),
        active_spec=spec.name,
    )
    output, candidate = repl_turn(
        case["command"],
        state,
        create_grammar(),
    )
    assert output == case["expected"]
    assert candidate is state
