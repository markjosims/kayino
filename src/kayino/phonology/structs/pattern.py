"""Named phonological expressions and their REPL commands."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from kayino.models import CommandMeta, FsaCompilationError, StructMeta
from kayino.phonology.acceptor import fsa
from kayino.phonology.models import Pattern
from kayino.repl.captures import (
    _index,
    _parse_text,
    _pattern_string,
    _string_pattern_word,
    _value_string,
    convert_captures,
)

if TYPE_CHECKING:
    from kayino.project import ProjectState


def validate_pattern(
    pattern: Pattern,
    state: ProjectState,
) -> None:
    """Require the value to compile with the project's symbol inventory."""
    try:
        fsa(
            pattern.value,
            state.phonology,
        )
    except Exception as error:
        raise FsaCompilationError(
            f"Pattern string {pattern.value} could not be compiled to an FSA: {error}"
        ) from error


pattern_meta = StructMeta(
    model=Pattern,
    aliases=("pat", "Pattern"),
    commands={
        ("add",): CommandMeta(
            pattern=rf"{_string_pattern_word} \s+ {_value_string}",
            convert=partial(
                convert_captures,
                converters={"value": _parse_text},
            ),
        ),
        ("remove",): CommandMeta(
            pattern=rf"({_pattern_string}|{_index})",
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
    },
    item_checks=(validate_pattern,),
)
