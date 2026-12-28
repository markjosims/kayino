"""Token commands and item validation."""

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import Token
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    parse_text,
    string_cap,
    word_cap,
)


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
            pattern=string_cap.format(argname="string"),
            convert=convert_partial,
            success=success,
        ),
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({word_cap.format(argname='string')}|{index_cap.format(argname='index')})",
            convert=convert_partial,
        ),
    },
)
