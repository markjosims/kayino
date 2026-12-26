"""Check whitespace validation at the public phonology entry points."""

import json
from pathlib import Path

import pytest

from kayino.phonology.acceptor import fsa
from kayino.phonology.core import normalize
from kayino.phonology.models import NormalizationSpec, Phonology, Token
from kayino.project import ProjectState

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "single_word_tests.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(
            case["text"],
            id=case["id"],
        )
        for case in _CASES
    ],
)
def test_fsa_rejects_whitespace(text: str) -> None:
    """Reject whitespace in byte mode and with an inventory symbol table."""
    registry = Phonology(symbol=(Token("a"),))
    with pytest.raises(
        ValueError,
        match="single word",
    ):
        fsa(text)
    for use_symbol_table in (
        False,
        True,
    ):
        with pytest.raises(
            ValueError,
            match="single word",
        ):
            fsa(
                text,
                registry,
                use_symbol_table=use_symbol_table,
            )


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(
            case["text"],
            id=case["id"],
        )
        for case in _CASES
    ],
)
def test_normalize_rejects_whitespace(text: str) -> None:
    """Reject whitespace even with an identity normalization spec."""
    with pytest.raises(
        ValueError,
        match="single word",
    ):
        normalize(
            text,
            NormalizationSpec(name="identity"),
            ProjectState(phonology=Phonology(symbol=(Token("a"),))),
        )
