"""Check expression rewrites through compilation, application and normalization."""

import json
from pathlib import Path
from typing import Any

import pynini
import pytest
from cattrs import structure
from pynini.lib.rewrite import lattice_to_strings

from kayino.phonology.acceptor import apply_fst_array
from kayino.phonology.core import compile_rewrite, normalize
from kayino.phonology.models import (
    NormalizationSpec,
    NormalizedWord,
    Pattern,
    Phonology,
    Rewrite,
    Token,
)
from kayino.project import ProjectState


def _cases(filename: str) -> list[dict[str, Any]]:
    """Load named rewrite examples from the module's JSONL fixtures."""
    path = Path(__file__).parent / "test_cases" / filename
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize(
    "case",
    _cases("cdrewrite_io.jsonl"),
    ids=lambda case: case["id"],
)
def test_rewrite_io(case: dict[str, Any]) -> None:
    """Apply the complete expression and preserve the original text boundaries."""
    phonology = (
        structure(
            case["phonology"],
            Phonology,
        )
        if "phonology" in case
        else None
    )
    rewrite = Rewrite(
        name=case["id"],
        **case["rule"],
    )
    compiled = compile_rewrite(
        rewrite,
        phonology,
    )
    result = apply_fst_array(
        case["text"],
        compiled,
        phonology,
    )
    assert result.string() == case["expected"]


@pytest.mark.parametrize(
    "case",
    _cases("cdrewrite_ambiguous.jsonl"),
    ids=lambda case: case["id"],
)
def test_ambiguous_outputs_require_a_choice(case: dict[str, Any]) -> None:
    """Expose all rewrite outputs and reject an ambiguous normalized word."""
    rewrite = Rewrite(
        case["id"],
        case["mapping"],
    )
    spec = NormalizationSpec(
        "ambiguous",
        steps=(rewrite.name,),
    )
    phonology = Phonology(
        rewrite=(rewrite,),
        normalizationspec=(spec,),
    )
    compiled = compile_rewrite(
        rewrite,
        phonology,
    )
    result = apply_fst_array(
        case["text"],
        compiled,
        phonology,
    )
    assert set(lattice_to_strings(result)) == set(case["outputs"])
    with pytest.raises(pynini.FstOpError):
        normalize(
            case["text"],
            spec,
            ProjectState(phonology=phonology),
        )


@pytest.mark.parametrize(
    "case",
    _cases("rewrite_order.jsonl"),
    ids=lambda case: case["id"],
)
def test_normalize_applies_contextual_steps_in_order(case: dict[str, Any]) -> None:
    """Resolve named rewrites in spec order before checking the resulting word."""
    spec = NormalizationSpec(
        "lenition",
        steps=tuple(case["steps"]),
        licit_patterns=("<Word>",),
    )
    state = ProjectState(
        phonology=Phonology(
            symbol=(
                Token("a"),
                Token("k"),
                Token("g"),
                Token("ɣ"),
                Pattern(
                    "<Word>",
                    "a(g|ɣ)",
                ),
            ),
            rewrite=(
                Rewrite(
                    "voice",
                    {"k": "g"},
                    left_context="a",
                ),
                Rewrite(
                    "lenite",
                    {"g": "ɣ"},
                    left_context="a",
                ),
            ),
            normalizationspec=(spec,),
        )
    )
    assert normalize(
        "ak",
        spec,
        state,
    ) == NormalizedWord(
        case["expected"],
        "licit",
        ("<Word>",),
    )


def test_compilation_cache_keeps_pattern_definitions_separate() -> None:
    """Alternating inventories must reuse only the matching pattern definition."""
    rewrite = Rewrite(
        "raise-vowel",
        {"<Target>": "i"},
    )
    first = Phonology(
        symbol=(
            Pattern(
                "<Target>",
                "e",
            ),
        )
    )
    second = Phonology(
        symbol=(
            Pattern(
                "<Target>",
                "ɛ",
            ),
        )
    )
    for phonology, expected in (
        (
            first,
            "i ɛ",
        ),
        (
            second,
            "e i",
        ),
        (
            first,
            "i ɛ",
        ),
    ):
        compiled = compile_rewrite(
            rewrite,
            phonology,
        )
        assert (
            apply_fst_array(
                "e ɛ",
                compiled,
                phonology,
            ).string()
            == expected
        )


@pytest.mark.parametrize(
    "case",
    _cases("cdrewrite_invalid.jsonl"),
    ids=lambda case: case["id"],
)
def test_malformed_expression_raises_at_compile_time(case: dict[str, Any]) -> None:
    """Validate each operand and context independently of the text to be rewritten."""
    with pytest.raises(ValueError):
        compile_rewrite(
            Rewrite(
                name=case["id"],
                **case["rule"],
            )
        )
