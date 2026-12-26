import json
from pathlib import Path
from typing import Any

import pytest
from attrs import asdict
from cattrs import structure

from kayino.corpus.models import Corpus, TextRecord
from kayino.phonology.models import (
    NormalizationSpec,
    Pattern,
    Phonology,
    Rewrite,
    Symbol,
    Token,
)
from kayino.project import ProjectState, handle_load, handle_save


def test_project_persistence_uses_current_collections(tmp_path: Path) -> None:
    """Persist concrete rewrites, ordered references, and lowercase corpus fields."""
    path = tmp_path / "project.json"
    state = ProjectState(
        corpus=Corpus(textrecord=(TextRecord(string="hello"),)),
        phonology=Phonology(
            symbol=(
                Pattern(
                    "<Word>",
                    "b+",
                ),
            ),
            rewrite=(
                Rewrite(
                    "voice",
                    {
                        "t": "d",
                        "p": "b",
                    },
                ),
                Rewrite(
                    "lenite",
                    {"d": "ð"},
                    left_context="a",
                    right_context="a",
                ),
            ),
            normalizationspec=(
                NormalizationSpec(
                    "demo",
                    steps=(
                        "voice",
                        "lenite",
                    ),
                    licit_patterns=("<Word>",),
                ),
            ),
        ),
        active_spec="demo",
    )
    arguments = {"path": str(path)}

    handle_save(
        arguments,
        state,
    )
    payload = json.loads(path.read_text())
    assert payload["phonology"]["rewrite"] == [
        {
            "name": "voice",
            "mapping": {
                "t": "d",
                "p": "b",
            },
            "left_context": "",
            "right_context": "",
        },
        {
            "name": "lenite",
            "mapping": {"d": "ð"},
            "left_context": "a",
            "right_context": "a",
        },
    ]
    assert payload["phonology"]["normalizationspec"][0]["steps"] == [
        "voice",
        "lenite",
    ]
    assert payload["corpus"] == {
        "textrecord": [asdict(state.corpus.textrecord[0])],
        "audiorecord": [],
    }

    _, restored = handle_load(
        arguments,
        ProjectState(),
    )
    assert restored == state


_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "serialize_structs.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]
_MODELS = {
    "token": Token,
    "pattern": Pattern,
    "rewrite": Rewrite,
    "normalizationspec": NormalizationSpec,
    "projectstate": ProjectState,
}


@pytest.mark.parametrize(
    "case",
    _CASES,
    ids=lambda case: case["id"],
)
def test_struct_json_round_trip(case: dict[str, Any]) -> None:
    """Restore a concrete struct or a tagged Symbol member from its JSON fields."""
    model = _MODELS[case["model"]]
    value = structure(
        case["fields"],
        model,
    )
    serialized = json.dumps(asdict(value))
    restored = structure(
        json.loads(serialized),
        Symbol if case.get("union") else model,
    )
    assert type(restored) is model
    assert restored == value


def test_file_text_json_round_trip(tmp_path: Path) -> None:
    """Round-trip text provenance using an existing source file."""
    source = tmp_path / "input.txt"
    source.write_text("hello")
    value = TextRecord(
        string="hello",
        source_type="file",
        source_value=source,
        translation="hello",
    )
    assert (
        structure(
            json.loads(json.dumps(asdict(value))),
            TextRecord,
        )
        == value
    )
