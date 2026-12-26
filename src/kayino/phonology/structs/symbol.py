"""Collection commands and shared namespace for tokens and patterns."""

import unicodedata
from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import Symbol
from kayino.repl.captures import convert_captures, index_cap, parse_text, string_cap
from kayino.repl.render import _all_unicode_points
from kayino.structs.item_hooks import unique_by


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


unique_by_partial = partial(
    unique_by,
    struct_type=Symbol,
    field="string",
)

symbol_meta = StructMeta(
    model=Symbol,
    aliases=("Symbol",),
    commands={
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({index_cap.format(argname='index')}|{string_cap.format(argname='string')})",
            convert=partial(
                convert_captures,
                converters={"string": parse_text, "index": int},
            ),
        ),
    },
    list_columns={"unicode_point": unicode_points, "unicode_name": unicode_names},
    collection_checks=(unique_by_partial,),
)
