"""Corpus text commands with optional ordinary source provenance."""

from functools import partial

from kayino.corpus.models import Text
from kayino.models import CommandMeta, StructMeta
from kayino.repl.captures import _parse_text, convert_captures, index, text


def success(item: Text) -> str:
    """Describe the new record's size."""
    return f"Added text ({len(item.string)} characters)"


text_meta = StructMeta(
    model=Text,
    aliases=("Text",),
    commands={
        ("add",): CommandMeta(
            pattern=text.format(argname="string"),
            convert=partial(
                convert_captures,
                converters={"string": _parse_text},
            ),
            success=success,
        ),
        ("remove",): CommandMeta(
            pattern=index.format(argname="index"),
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
    },
)
