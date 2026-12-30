"""Capture fragments and conversions shared by command declarations."""

import re
from collections.abc import Callable
from functools import partial
from typing import Any

from attrs import frozen

from kayino.models import FeatvecConfictError, MappingConflictError


@frozen
class Capture:
    """Declare a REPL capture on an attrs field.

    A field type that includes None makes the capture optional. Give the
    field a default if an add command can omit it.
    """

    pattern: str
    convert: Callable[[str], Any] | None = None


@frozen
class OptionalCapture:
    """Allow a command to omit this field's capture and its separator.

    Place this marker alongside a Capture in Annotated for a field whose
    type excludes None. An omitted capture supplies no value, so a field
    used by add needs a model default.
    """


"""
### Captures

Reusable regex captures for various argument types.
"""
word_or_quoted_regex = r'("[^"]+"|[^\s]+)'
featval_regex = r"(\w+)=(\w+)"
# Shared by the command grammar and the rewrite mapping parser.
mapping_pair = rf"{word_or_quoted_regex}\s+>\s+{word_or_quoted_regex}"

index_regex = r"(?P<{argname}>\d+)"
floatnum_regex = r"(?P<{argname}>\d+(\.\d+)?)"
word_regex = r"(?P<{argname}>\w+)"
wordlist_regex = r"(?P<{argname}>\w[\w\s]*)"
string_regex = rf"(?P<{{argname}}>{word_or_quoted_regex})"
pattern_string_regex = r"(?P<{argname}><\w+>)"
text_regex = r"(?P<{argname}>.*)"
quoted_regex = r'"(?P<{argname}>[^"]*)"'
featvec_regex = r"<:(?P<{argname}>(\w+=\w+,\s*)*(\w+=\w+),?\s*):>"
featnames_regex = r"<:(?P<{argname}>(\w+,\s*)*(\w+),?\s*):>"

"""
### Arguments

Reusable pre-populated captures or groups of captures.
"""

word_or_index_arg = (
    rf"({word_regex.format(argname='name')}|{index_regex.format(argname='index')})"
)
uuid_prefix_arg = r"id:(?P<uuid_prefix>[0-9a-fA-F]+)"
index_or_uuid_arg = rf"({index_regex.format(argname='index')}|{uuid_prefix_arg})"
featval_arg = (
    word_regex.format(argname="feature_name")
    + "="
    + word_regex.format(argname="feature_value")
)
named_apply_args = rf"({word_regex.format(argname='name')} \s+ ({index_regex.format(argname='index')}|{quoted_regex.format(argname='text')}|{text_regex.format(argname='text')}))"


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


def parse_featvec(text: str) -> dict[str, str]:
    """Decode feature assignments and reject duplicate feature names."""
    featvec = {}
    for feature, value in re.findall(
        featval_regex,
        text,
    ):
        if feature in featvec:
            raise FeatvecConfictError(f"Duplicate feature: {feature}")
        featvec[feature] = value
    return featvec


def parse_featnames(text: str) -> list[str]:
    """Split a feature-name capture on commas."""
    return text.split(",")


word_or_quoted_cap = Capture(word_or_quoted_regex)
featval_cap = Capture(featval_regex)
index_cap = Capture(index_regex)
floatnum_cap = Capture(floatnum_regex)
word_cap = Capture(word_regex)
wordlist_cap = Capture(
    wordlist_regex,
    convert=str.split,
)
string_cap = Capture(string_regex)
pattern_string_cap = Capture(pattern_string_regex)
text_cap = Capture(text_regex)
quoted_cap = Capture(quoted_regex)
featvec_cap = Capture(
    featvec_regex,
    convert=parse_featvec,
)
featnames_cap = Capture(
    featnames_regex,
    convert=parse_featnames,
)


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
