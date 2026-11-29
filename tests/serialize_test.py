import json
from pathlib import Path

import pytest
from attrs import asdict
from cattrs import structure

from kayino.corpus.models import Corpus, Text
from kayino.phonology.models import (
    CdrewriteArgs,
    CdrewriteNorm,
    MappingNorm,
    NormalizationSpec,
    NormStep,
    Pattern,
    PrebuiltNorm,
    Symbol,
    Token,
)
from kayino.project import ProjectState
from kayino.repl.project_commands import handle_load, handle_save


def test_project_persistence_uses_lowercase_corpus_field(tmp_path: Path) -> None:
    """Save corpus records under the current key and load them back."""
    path = tmp_path / "project.json"
    state = ProjectState(
        corpus=Corpus(text=(Text(string="hello"),)),
    )
    arguments = {"path": str(path)}

    handle_save(
        arguments,
        state,
    )
    payload = json.loads(path.read_text())
    assert payload["corpus"] == {"text": [asdict(state.corpus.text[0])]}

    _, restored = handle_load(
        arguments,
        ProjectState(),
    )
    assert restored == state


@pytest.mark.parametrize(
    "value, struct_type",
    [
        (Token(string="a"), Token),
        (Pattern(string="a", value="a+"), Pattern),
        (PrebuiltNorm(name="lowercase"), PrebuiltNorm),
        (MappingNorm(name="replace", data={"a": "b"}), MappingNorm),
        (
            CdrewriteNorm(
                name="rewrite",
                data=CdrewriteArgs(input_str="a", output_str="b"),
            ),
            CdrewriteNorm,
        ),
        (
            NormalizationSpec(
                name="english", steps=("lowercase",), licit_patterns=("[a-z]+",)
            ),
            NormalizationSpec,
        ),
        (Text(string="hello", source_type="file", source_value="input.txt"), Text),
        (
            ProjectState(
                corpus=Corpus(text=(Text(string="hello"),)),
                active_spec="english",
            ),
            ProjectState,
        ),
    ],
)
def test_struct_json_round_trip(value, struct_type):
    json_string = json.dumps(asdict(value))

    restored = structure(json.loads(json_string), struct_type)

    assert restored == value


@pytest.mark.parametrize(
    "value, union_type",
    [
        (Token(string="a"), Symbol),
        (Pattern(string="a", value="a+"), Symbol),
        (PrebuiltNorm(name="lowercase"), NormStep),
        (MappingNorm(name="replace", data={"a": "b"}), NormStep),
        (
            CdrewriteNorm(
                name="rewrite",
                data=CdrewriteArgs(input_str="a", output_str="b"),
            ),
            NormStep,
        ),
    ],
)
def test_union_json_round_trip(value, union_type):
    json_string = json.dumps(asdict(value))

    restored = structure(json.loads(json_string), union_type)

    assert type(restored) is type(value)
    assert restored == value
