"""Named phonological expressions and their REPL commands."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from kayino.models import CommandMeta, FsaCompilationError, StructMeta
from kayino.phonology.acceptor import fsa
from kayino.phonology.models import Pattern
from kayino.repl.captures import (
    _parse_text,
    convert_captures,
    index,
    pattern_string,
    string,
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
            pattern=rf"{pattern_string.format(argname='string')} \s+ {string.format(argname='value')}",
            convert=partial(
                convert_captures,
                converters={"value": _parse_text},
            ),
        ),
        ("remove",): CommandMeta(
            pattern=rf"({pattern_string.format(argname='pattern')}|{index.format(argname='index')})",
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
    },
    item_checks=(validate_pattern,),
)
