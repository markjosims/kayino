"""Capture fragments and conversions shared by command declarations."""

import re
from collections.abc import Callable
from functools import partial
from typing import Any

from kayino.models import MappingConflictError

"""
### Captures

Reusable regex captures for various argument types.
"""
word_or_quoted_cap = r'("[^"]+"|[^\s]+)'
featval_cap = r"(\w+)=(\w+)"
# Shared by the command grammar and the rewrite mapping parser.
mapping_pair = rf"{word_or_quoted_cap}\s+>\s+{word_or_quoted_cap}"

index_cap = r"(?P<{argname}>\d+)"
floatnum_cap = r"(?P<{argname}>\d+(\.\d+)?)"
word_cap = r"(?P<{argname}>\w+)"
wordlist_cap = r"(?P<{argname}>\w[\w\s]*)"
string_cap = rf"(?P<{{argname}}>{word_or_quoted_cap})"
pattern_string_cap = r"(?P<{argname}><\w+>)"
text_cap = r"(?P<{argname}>.*)"
quoted_cap = r'"(?P<{argname}>[^"]*)"'
featvec_cap = r"<:(?P<{argname}>(\w+=\w+,\s*)*(\w+=\w+),?\s*):>"
featnames_cap = r"<:(?P<{argname}>(\w+,\s*)*(\w+),?\s*):>"

"""
### Arguments

Reusable pre-populated captures or groups of captures.
"""

word_or_index_arg = (
    rf"({word_cap.format(argname='name')}|{index_cap.format(argname='index')})"
)
featval_arg = (
    word_cap.format(argname="feature_name")
    + "="
    + word_cap.format(argname="feature_value")
)
named_apply_args = rf"({word_cap.format(argname='name')} \s+ ({index_cap.format(argname='index')}|{quoted_cap.format(argname='text')}|{text_cap.format(argname='text')}))"


def parse_text(text: str) -> str:
    """Decode quoted text and the command syntax for an empty string."""
    value = text.strip('"').removesuffix(";")
    return "" if value == "<Empty>" else value


def parse_mapping(text: str) -> dict[str, str]:
    """Decode an initial rewrite mapping and reject repeated inputs."""
    mapping = {}
    for raw_input, raw_output in re.findall(
        mapping_pair,
        text,
    ):
        input_string = parse_text(raw_input)
        if input_string in mapping:
            raise MappingConflictError(f"Duplicate intab: {input_string!r}")
        mapping[input_string] = parse_text(raw_output)
    return mapping


def convert_captures(
    captures: dict[str, Any],
    converters: dict[str, Callable[[str], Any]],
    renames: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Apply the command's converters and optional capture renames."""
    names = renames or {}
    return {
        names.get(
            name,
            name,
        ): converters[name](value) if name in converters else value
        for name, value in captures.items()
    }


def arguments(*patterns: str) -> str:
    """Join required REPL arguments with whitespace."""
    return r" \s+ ".join(patterns)


def capture_converters(
    **converters: Callable[[str], Any],
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Bind decoders to their named captures for use by a command."""
    return partial(
        convert_captures,
        converters=converters,
    )
