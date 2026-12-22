"""Named phonological expressions and their REPL commands."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.hooks import validate_pattern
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


def select_pattern(
    kwargs: dict,
    state: ProjectState,
) -> tuple[Pattern, dict]:
    """Resolve the named mapping and translate captures to a field mutation."""
    item = fetch_struct(
        "pattern",
        "string",
        kwargs["string"],
        state.phonology,
    )
    value = kwargs["value"]
    return item, {"value": value}


convert_partial = partial(
    convert_captures,
    converters={
        "value": parse_text,
        "index": int,
    },
)

pattern_meta = StructMeta(
    model=Pattern,
    aliases=("pat", "Pattern"),
    commands={
        ("add",): CommandMeta(
            pattern=rf"{pattern_string.format(argname='string')} \s+ {string.format(argname='value')}",
            convert=convert_partial,
        ),
        ("remove",): CommandMeta(
            pattern=rf"({pattern_string.format(argname='string')}|{index.format(argname='index')})",
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
        ("update",): CommandMeta(
            pattern=rf"({pattern_string.format(argname='string')}|{index.format(argname='index')}) \s+ "
            + string.format(argname="value"),
            convert=convert_partial,
            mutation=select_pattern,
        ),
    },
    item_checks=(validate_pattern,),
)
