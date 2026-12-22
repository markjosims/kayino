import json
from pathlib import Path

import pytest
from cattrs import structure

from kayino.phonology.core import apply_mappings, apply_step
from kayino.phonology.models import MappingNorm

MAPPING_FILE = Path(__file__).parent / "test_cases" / "mapping_tests.jsonl"
MAPPINGS = [json.loads(line) for line in MAPPING_FILE.read_bytes().splitlines()]


@pytest.mark.parametrize("mapping_test", MAPPINGS)
def test_no_transitivity(mapping_test):
    text = mapping_test["text"]
    expected = mapping_test["expected"]
    mappings = mapping_test["mappings"]

    result = apply_mappings(text, mappings)
    assert result == expected

    map_step = structure(
        {"name": "test", "data": mappings},
        MappingNorm,
    )
    result = apply_step(text, map_step)
    assert result == expected
