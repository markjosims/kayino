"""Morphological features and their REPL commands"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from kayino.models import CommandMeta, FsaCompilationError, StructMeta
from kayino.phonology.acceptor import fsa
from kayino.phonology.models import Pattern
from kayino.repl.captures import (
    convert_captures,
    index,
    parse_text,
    pattern_string,
    string,
)
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState

type Arguments = dict[str, Any]


def select_pattern(
    arguments: Arguments,
    state: ProjectState,
) -> tuple[Pattern, Arguments]:
    """Resolve the named mapping and translate captures to a field mutation."""
    item = fetch_struct(
        "pattern",
        "string",
        arguments["string"],
        state.phonology,
    )
    value = arguments["value"]
    return item, {"value": value}


pattern_meta = StructMeta(
    model=Pattern,
    aliases=("pat", "Pattern"),
    commands={
        ("add",): CommandMeta(
            pattern=rf"{pattern_string.format(argname='string')} \s+ {string.format(argname='value')}",
            convert=partial(
                convert_captures,
                converters={"value": parse_text},
            ),
        ),
        ("remove",): CommandMeta(
            pattern=rf"({pattern_string.format(argname='string')}|{index.format(argname='index')})",
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
        ("update",): CommandMeta(
            pattern=rf"({pattern_string.format(argname='string')}|{index.format(argname='index')}) \s+ "
            + string.format(argname="value"),
            convert=partial(
                convert_captures,
                converters={"value": parse_text, "index": int},
            ),
            mutation=select_pattern,
        ),
    },
    item_checks=(validate_pattern,),
)
