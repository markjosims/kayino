"""Exercise contextual and exclusion rewrites on their original input strings."""

import json
from pathlib import Path
from typing import Any

import pytest
from cattrs import structure

from kayino.phonology.acceptor import apply_fst_array
from kayino.phonology.core import compile_rewrite
from kayino.phonology.models import Phonology, Rewrite

_CASES = [
    json.loads(line)
    for filename in (
        "cdrewrite_context.jsonl",
        "cdrewrite_exclusion_tests.jsonl",
    )
    for line in (Path(__file__).parent / "test_cases" / filename)
    .read_text(encoding="utf-8")
    .splitlines()
]


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=lambda case: case["id"],
)
def test_contextual_rewrite(case: dict[str, Any]) -> None:
    """Preserve context adjacency, inventory-sensitive matches and literal delimiters."""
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
