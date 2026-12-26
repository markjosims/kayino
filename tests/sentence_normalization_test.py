"""Check word-level normalization and its rendering through the REPL."""

import json
from pathlib import Path
from typing import Any

import pytest
from prompt_toolkit.formatted_text import FormattedText, fragment_list_to_text

from kayino.corpus.models import Corpus, TextRecord
from kayino.phonology import core
from kayino.phonology.models import (
    NormalizationSpec,
    NormalizedWord,
    Pattern,
    Phonology,
    Rewrite,
    Token,
)
from kayino.project import ProjectState
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar

_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "sentence_normalization.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


@pytest.fixture
def sentence_project() -> ProjectState:
    """Provide a corpus with licensed words, unlicensed words, and OOV tokens."""
    spec = NormalizationSpec(
        name="words",
        steps=("accent",),
        licit_patterns=("<Word>",),
    )
    return ProjectState(
        phonology=Phonology(
            symbol=(
                Token("a"),
                Token("é"),
                Token("ŋ"),
                Pattern(
                    string="<Word>",
                    value="é",
                ),
            ),
            rewrite=(
                Rewrite(
                    name="accent",
                    mapping={"a": "é"},
                ),
            ),
            normalizationspec=(spec,),
        ),
        corpus=Corpus(
            textrecord=(
                TextRecord("a ŋ x"),
                TextRecord("a z"),
            )
        ),
        active_spec=spec.name,
    )


@pytest.mark.parametrize(
    "case",
    [case for case in _CASES if "word" in case],
    ids=lambda case: case["id"],
)
def test_normalize_returns_word_record(
    case: dict[str, Any],
    sentence_project: ProjectState,
) -> None:
    """Return a NormalizedWord for each licensing outcome, including OOV."""
    registry = sentence_project.phonology
    word, status, payload = case["expected"]
    assert core.normalize(
        case["word"],
        registry.normalizationspec[0],
        sentence_project,
    ) == NormalizedWord(
        word=word,
        status=status,
        payload=tuple(payload) if payload is not None else None,
    )


@pytest.mark.parametrize(
    "case",
    [case for case in _CASES if "sentence" in case],
    ids=lambda case: case["id"],
)
def test_normalize_sentence(
    case: dict[str, Any],
    sentence_project: ProjectState,
) -> None:
    """Return one normalized record per word in input order."""
    registry = sentence_project.phonology
    expected = tuple(
        NormalizedWord(
            word=word,
            status=status,
            payload=tuple(payload) if payload is not None else None,
        )
        for word, status, payload in case["expected"]
    )
    assert (
        core.normalize_sentence(
            case["sentence"],
            registry.normalizationspec[0],
            registry,
        )
        == expected
    )


@pytest.mark.parametrize(
    "case",
    [case for case in _CASES if "command" in case],
    ids=lambda case: case["id"],
)
def test_sentence_repl(
    case: dict[str, Any],
    sentence_project: ProjectState,
) -> None:
    """Check rendered content without depending on table borders or ANSI styling."""
    output, state = repl_turn(
        case["command"],
        sentence_project,
        create_grammar(),
    )
    assert state is sentence_project
    assert isinstance(
        output,
        (
            str,
            FormattedText,
        ),
    )
    rendered = (
        output
        if isinstance(
            output,
            str,
        )
        else fragment_list_to_text(output)
    )
    if "expected" in case:
        assert rendered.strip() == case["expected"]
    if "words" in case:
        assert rendered.split() == case["words"]
    for fragment in case.get(
        "contains",
        (),
    ):
        assert fragment in rendered
    for fragment in case.get(
        "excludes",
        (),
    ):
        assert fragment not in rendered
