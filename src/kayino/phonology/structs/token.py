"""Token commands and item validation."""

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import Token
from kayino.repl.captures import _index, _parse_text, _string, convert_captures
from kayino.structs.add_hooks import nonempty_string


def success(item: Token) -> str:
    """Confirm the inventory surface that was added."""
    return f"Added token {item.string}"


token_meta = StructMeta(
    model=Token,
    aliases=("token", "tok", "Token"),
    commands={
        ("add",): CommandMeta(
            pattern=_string,
            convert=partial(
                convert_captures,
                converters={"string": _parse_text},
            ),
            success=success,
        ),
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({_string}|{_index})",
            convert=partial(
                convert_captures,
                converters={"string": _parse_text, "index": int},
            ),
        ),
    },
    item_checks=(nonempty_string,),
)
