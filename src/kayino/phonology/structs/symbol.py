"""Collection commands and shared namespace for tokens and patterns."""

import unicodedata
from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import Symbol
from kayino.repl.captures import _parse_text, convert_captures, index, string
from kayino.repl.render import _all_unicode_points
from kayino.structs.add_hooks import unique_by


def unicode_points(symbol: Symbol) -> str:
    """List the code points of the inventory surface."""
    return _all_unicode_points(symbol.string)


def unicode_names(symbol: Symbol) -> str:
    """List Unicode character names, including a fallback for unnamed values."""
    return " ".join(
        unicodedata.name(
            char,
            "<unnamed>",
        )
        for char in symbol.string
    )


symbol_meta = StructMeta(
    model=Symbol,
    aliases=("Symbol",),
    commands={
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({index.format(argname='index')}|{string.format(argname='string')})",
            convert=partial(
                convert_captures,
                converters={"string": _parse_text, "index": int},
            ),
        ),
    },
    list_columns={"unicode_point": unicode_points, "unicode_name": unicode_names},
    collection_checks=(
        partial(
            unique_by,
            struct_type=Symbol,
            field="string",
        ),
    ),
)
