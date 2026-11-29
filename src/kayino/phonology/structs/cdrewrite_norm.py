"""Commands for contextual rewrite rules."""

import re
from functools import partial

from kayino.models import Arguments, CommandMeta, StructMeta
from kayino.phonology.models import CdrewriteNorm
from kayino.repl.captures import (
    _index,
    _name_word,
    _word_or_quoted,
    convert_captures,
)

_rwr_args = (
    rf"(?P<rwr_args>(?P<input_str>{_word_or_quoted})\s+>\s+"
    rf"(?P<output_str>{_word_or_quoted})"
    rf"(\s+L:(?P<left_context>{_word_or_quoted}))?"
    rf"(\s+R:(?P<right_context>{_word_or_quoted}))?)"
)


def _parse_rewrite_args(text: str) -> dict[str, str]:
    """Decode the rewrite capture into its fields and optional contexts."""
    match = re.fullmatch(
        _rwr_args,
        text,
    )
    if match is None:
        raise ValueError("Invalid rewrite arguments")
    return {
        name: value
        for name, value in match.groupdict().items()
        if name != "rwr_args" and value is not None
    }


def convert_rewrite(captures: Arguments) -> Arguments:
    """Collect nested rewrite captures into the struct's data field."""
    arguments = {
        key: value
        for key, value in captures.items()
        if key
        not in {
            "input_str",
            "output_str",
            "left_context",
            "right_context",
            "rwr_args",
        }
    }
    arguments["data"] = _parse_rewrite_args(captures["rwr_args"])
    return arguments


cdrewrite_norm_meta = StructMeta(
    model=CdrewriteNorm,
    aliases=("rwr", "rule", "CdrewriteNorm"),
    commands={
        ("add",): CommandMeta(
            pattern=rf"{_name_word} \s+ {_rwr_args}",
            convert=convert_rewrite,
        ),
        ("remove",): CommandMeta(
            pattern=rf"({_name_word}|{_index})",
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
    },
)
