"""Token commands and item validation."""

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import Token
from kayino.repl.captures import _parse_text, convert_captures, index, string
from kayino.structs.add_hooks import nonempty_string


def success(item: Token) -> str:
    """Confirm the inventory surface that was added."""
    return f"Added token {item.string}"


token_meta = StructMeta(
    model=Token,
    aliases=("token", "tok", "Token"),
    commands={
        ("add",): CommandMeta(
            pattern=string.format(argname="string"),
            convert=partial(
                convert_captures,
                converters={"string": _parse_text},
            ),
            success=success,
        ),
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({string.format(argname='string')}|{index.format(argname='index')})",
            convert=partial(
                convert_captures,
                converters={"string": _parse_text, "index": int},
            ),
        ),
    },
    item_checks=(nonempty_string,),
)
