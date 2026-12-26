"""Check OOV report counts and command behavior for a named normalization spec."""

import json
import string
from pathlib import Path

import pynini
import pytest

from kayino.corpus.models import Corpus, TextRecord
from kayino.phonology import core
from kayino.phonology.models import (
    NormalizationSpec,
    Pattern,
    Phonology,
    Rewrite,
    Token,
)
from kayino.project import ProjectState
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar, parse_command
from kayino.repl.styles import STATUS_STYLES

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "corpus_oov_commands.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


def test_oov_report_counts_normalized_corpus_after_fsa_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Continue counting subsequent words after a normalized word fails to compile."""
    spec = NormalizationSpec(
        "test",
        steps=("lowercase",),
        licit_patterns=("<A>",),
    )
    registry = Phonology(
        normalizationspec=(spec,),
        rewrite=(
            Rewrite(
                name="lowercase",
                mapping={letter.upper(): letter for letter in string.ascii_lowercase},
            ),
        ),
        symbol=(
            Token("a"),
            Token("b"),
            Token("e"),
            Pattern(
                "<A>",
                "a",
            ),
        ),
    )
    state = ProjectState(
        phonology=registry,
        active_spec=spec.name,
        corpus=Corpus(
            textrecord=tuple(
                TextRecord(text)
                for text in (
                    "XX",
                    "E",
                    "A",
                    "B",
                    "xY",
                    "A",
                )
            )
        ),
    )
    fsa = core.fsa

    def compile_text(
        text: str,
        phonology: Phonology,
    ) -> pynini.Fst:
        """Fail only the word reserved for the report's compilation-error bucket."""
        if text == "e":
            raise pynini.FstStringCompilationError("test compilation failure")
        return fsa(
            text,
            phonology,
        )

    monkeypatch.setattr(
        core,
        "fsa",
        compile_text,
    )

    message, returned_state = repl_turn(
        "oov report",
        state,
        create_grammar(),
    )

    assert message.splitlines() == [
        "Corpus report for test",
        "OOV character occurrences: 4",
        "Distinct OOV characters: 2",
        "Licit texts: 2",
        "Texts with OOV tokens: 2",
        "Texts with FSA compilation errors: 1",
        "Texts with illicit patterns: 1",
    ]
    assert returned_state is state


def test_oov_report_with_empty_corpus() -> None:
    """An empty corpus contributes zero to every outcome."""
    spec = NormalizationSpec("test")
    state = ProjectState(
        phonology=Phonology(normalizationspec=(spec,)),
        active_spec=spec.name,
    )

    message, returned_state = repl_turn(
        "oov report",
        state,
        create_grammar(),
    )

    assert message.splitlines() == [
        "Corpus report for test",
        "OOV character occurrences: 0",
        "Distinct OOV characters: 0",
        "Licit texts: 0",
        "Texts with OOV tokens: 0",
        "Texts with FSA compilation errors: 0",
        "Texts with illicit patterns: 0",
    ]
    assert returned_state is state


def test_oov_report_requires_active_spec() -> None:
    """Report an absent active spec while preserving the original state."""
    state = ProjectState()

    message, returned_state = repl_turn(
        "oov report",
        state,
        create_grammar(),
    )

    assert message.startswith("NoActiveSpecError:")
    assert returned_state is state


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=lambda case: case["id"],
)
def test_existing_oov_commands_still_parse(case: dict[str, str]) -> None:
    """Resolve each return mode and requested report type through the grammar."""
    oov_type = case["oov_type"]
    return_type = case["return_type"]
    assert parse_command(
        f"oov {oov_type} {return_type}",
        create_grammar(),
    ) == {
        "verb": "oov",
        "oov_type": oov_type,
        "return_type": return_type,
    }


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=lambda case: case["id"],
)
def test_oov_no_matches_has_success_message(case: dict[str, str]) -> None:
    """Return a styled success message when no words match the requested report."""
    oov_type = case["oov_type"]
    return_type = case["return_type"]
    message = case["message"]
    spec = NormalizationSpec(
        "test",
        licit_patterns=("<A>",),
    )
    registry = Phonology(
        normalizationspec=(spec,),
        symbol=(
            Token("a"),
            Pattern(
                "<A>",
                "a",
            ),
        ),
    )
    state = ProjectState(
        phonology=registry,
        active_spec=spec.name,
        corpus=Corpus(textrecord=(TextRecord("a"),)),
    )

    response, returned_state = repl_turn(
        f"oov {oov_type} {return_type}",
        state,
        create_grammar(),
    )

    assert list(response) == [
        (
            STATUS_STYLES.success.value,
            message,
        )
    ]
    assert returned_state is state
