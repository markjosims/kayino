import json
from pathlib import Path

import pytest
from attrs import asdict, evolve, fields
from cattrs import structure

from kayino.corpus.models import TextRecord
from kayino.models import DuplicateStructError, KayinoError
from kayino.phonology.acceptor import tokenize_str
from kayino.phonology.models import Pattern, Symbol, Token
from kayino.project import ProjectState
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar, parse_command
from kayino.repl.styles import TOKEN_STYLES
from kayino.structs.engine import add
from kayino.structs.query import get_collection, ownership_map

cases = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases/skeleton_tokenization.jsonl")
    .read_text()
    .splitlines()
]


@pytest.mark.parametrize("case", cases, ids=lambda case: case["id"])
def test_tokenizer_matches_existing_behavior(case):
    state = ProjectState()
    for value in ("c", "ch", "a"):
        _, state = add(Token, {"string": value}, state)
    assert [
        [t.kind, t.string] for t in tokenize_str(case["text"], state.phonology)
    ] == case["expected"]


def test_transcript():
    state = ProjectState()
    grammar = create_grammar()
    for line in ("add tok c", "add tok ch", "add tok a", "add text chax"):
        _, state = repl_turn(line, state, grammar)
    assert [t.string for t in get_collection(state, Symbol)] == ["c", "ch", "a"]
    assert state.corpus.textrecord[0].string == "chax"
    literal, same = repl_turn("tokenize chax", state, grammar)
    indexed, _ = repl_turn("tkz 0", state, grammar)
    assert literal == indexed and same is state
    result_styles = [style for style, _ in literal if style != TOKEN_STYLES.separator]
    expected_styles = [
        TOKEN_STYLES.token,
        TOKEN_STYLES.token,
        TOKEN_STYLES.oov,
    ]
    assert result_styles == expected_styles
    for line in ("add tok ch", "tkz 1", 'add tok ""', "nonsense"):
        response, unchanged = repl_turn(line, state, grammar)
        assert isinstance(response, str) and response and unchanged is state
    assert repl_turn("tkz 0", state, grammar)[0] == literal
    assert parse_command("tkz 0", grammar)["index"] == 0
    assert parse_command('tkz "0"', grammar)["text"] == "0"
    assert parse_command("tokenize a x", grammar)["text"] == "a x"
    assert (
        repl_turn("tokenize ch+a", state, grammar)[0]
        == repl_turn('tkz "ch+a"', state, grammar)[0]
    )


def test_backend_and_round_trip(tmp_path: Path) -> None:
    """Exercise backend operations with an existing text provenance file."""
    source = tmp_path / "sample.txt"
    source.write_text("ch")
    state = ProjectState()
    _, state = add(Token, {"string": "ch"}, state)
    _, state = add(
        TextRecord,
        {
            "string": "ch",
            "source_type": "file",
            "source_value": str(source),
        },
        state,
    )
    _, state = add(TextRecord, {"string": "chch"}, state)
    assert (
        ownership_map(state)[Token]
        == ownership_map(state)[Pattern]
        == ownership_map(state)[Symbol]
    )
    assert ownership_map(state)[TextRecord] != ownership_map(state)[Token]
    assert get_collection(state, Token) == get_collection(state, Symbol)
    state_with_pattern = evolve(
        state,
        phonology=evolve(
            state.phonology, symbol=state.phonology.symbol + (Pattern("other", "ch"),)
        ),
    )
    assert len(get_collection(state_with_pattern, Token)) == 1
    assert len(get_collection(state_with_pattern, Symbol)) == 2
    with pytest.raises(DuplicateStructError):
        add(Token, {"string": "other"}, state_with_pattern)
    with pytest.raises(DuplicateStructError):
        add(Token, {"string": "ch"}, state)
    with pytest.raises(KayinoError):
        add(Token, {"string": ""}, state)
    with pytest.raises(TypeError):
        add(Symbol, {"string": "a"}, state)
    assert tokenize_str(
        state.corpus.textrecord[0].string, state.phonology
    ) == tokenize_str("ch", state.phonology)
    restored = structure(json.loads(json.dumps(asdict(state))), ProjectState)
    assert restored == state
    clone = TextRecord(
        "ch",
        "file",
        str(source),
    )
    for field in fields(TextRecord):
        state_value = getattr(restored.corpus.textrecord[0], field.name)
        clone_value = getattr(
            clone,
            field.name,
        )
        if field.name == "_id":
            state_value != clone_value
        else:
            state_value == clone_value
