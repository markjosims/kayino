"""Token commands and item validation."""

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import Token
from kayino.repl.captures import convert_captures, index, parse_text, string
from kayino.structs.add_hooks import nonempty_string


def success(item: Token) -> str:
    """Confirm the inventory surface that was added."""
    return f"Added token {item.string}"


convert_partial = partial(
    convert_captures,
    converters={"string": parse_text},
)
token_meta = StructMeta(
    model=Token,
    aliases=("token", "tok", "Token"),
    commands={
        ("add",): CommandMeta(
            pattern=string.format(argname="string"),
            convert=convert_partial,
            success=success,
        ),
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({string.format(argname='string')}|{index.format(argname='index')})",
            convert=convert_partial,
        ),
    },
    item_checks=(nonempty_string,),
)
