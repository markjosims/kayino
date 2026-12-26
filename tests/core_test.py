"""Check literal mappings and the boundary for expression compilation."""

import json
from pathlib import Path
from typing import Any

import pytest

from kayino.phonology.acceptor import apply_fst_array
from kayino.phonology.core import compile_rewrite
from kayino.phonology.models import Pattern, Phonology, Rewrite


def _cases(filename: str) -> list[dict[str, Any]]:
    """Read the mapping examples identified in each parameterized test."""
    path = Path(__file__).parent / "test_cases" / filename
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize(
    "case",
    _cases("mapping_tests.jsonl"),
    ids=lambda case: case["id"],
)
def test_no_transitivity(case: dict[str, Any]) -> None:
    """Apply all literal pairs in one rewrite without rewriting their outputs."""
    phonology = Phonology()
    rewrite = Rewrite(
        case["id"],
        case["mapping"],
    )
    compiled = compile_rewrite(
        rewrite,
        phonology,
    )
    assert (
        apply_fst_array(
            case["text"],
            compiled,
            phonology,
        ).string()
        == case["expected"]
    )


@pytest.mark.parametrize(
    "case",
    _cases("rewrite_multiple_pairs_invalid.jsonl"),
    ids=lambda case: case["id"],
)
def test_multiple_pairs_reject_expressions_at_compilation(case: dict[str, Any]) -> None:
    """A defined pattern or valid operator on either side requires exactly one pair."""
    phonology = Phonology(
        symbol=(
            Pattern(
                "<Vowel>",
                "(i|u)",
            ),
        )
    )
    rewrite = Rewrite(
        case["id"],
        case["mapping"],
    )
    with pytest.raises(ValueError):
        compile_rewrite(
            rewrite,
            phonology,
        )
