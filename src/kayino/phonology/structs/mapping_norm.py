"""Commands and field transformations for mapping normalization steps."""

from __future__ import annotations

import re
from functools import partial
from typing import TYPE_CHECKING

from frozendict import frozendict

from kayino.models import Arguments, CommandMeta, MappingConflictError, StructMeta
from kayino.phonology.models import MappingNorm
from kayino.repl.captures import (
    _description_quoted,
    _index,
    _name_word,
    _parse_text,
    _word_or_quoted,
    convert_captures,
)
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


_mapping_pair = rf"{_word_or_quoted}\s+>\s+{_word_or_quoted}"
_mapping = rf"(?P<mapping>({_mapping_pair}\s*;\s+)*({_mapping_pair};?)?)"


def _parse_mapping(text: str) -> dict[str, str]:
    """Decode the mapping capture and reject repeated input strings."""
    mapping = {}
    for raw_input, raw_output in re.findall(
        _mapping_pair,
        text,
    ):
        input_string = _parse_text(raw_input)
        if input_string in mapping:
            raise MappingConflictError(f"Duplicate intab: {input_string!r}")
        mapping[input_string] = _parse_text(raw_output)
    return mapping


def append_pair(
    mapping: frozendict[str, str],
    pair: tuple[str, str],
) -> frozendict[str, str]:
    """Set the output for the provided input key."""
    key, value = pair
    return mapping | {key: value}


def pop_pair(
    mapping: frozendict[str, str],
    key: str,
) -> frozendict[str, str]:
    """Remove the input key if present."""
    return frozendict({name: value for name, value in mapping.items() if name != key})


def select_mapping(
    arguments: Arguments,
    state: ProjectState,
) -> tuple[MappingNorm, Arguments]:
    """Resolve the named mapping and translate captures to a field mutation."""
    item = fetch_struct(
        "mappingnorm",
        "name",
        arguments["name"],
        state.phonology,
    )
    value = arguments["intab"]
    if "outtab" in arguments:
        value = (value, arguments["outtab"])
    return item, {"data": value}


mapping_norm_meta = StructMeta(
    model=MappingNorm,
    aliases=("map", "MappingNorm"),
    commands={
        ("add",): CommandMeta(
            pattern=rf"{_name_word} \s+ {_mapping} (\s+ {_description_quoted})?",
            convert=partial(
                convert_captures,
                converters={"mapping": _parse_mapping, "description": _parse_text},
                renames={"mapping": "data"},
            ),
        ),
        ("remove",): CommandMeta(
            pattern=rf"({_name_word}|{_index})",
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
        ("map", "append"): CommandMeta(
            pattern=(
                rf"((?P<verb>map) \s+ {_name_word} \s+ (?P<subverb>app(end)?)"
                rf"\s+ (?P<intab>{_word_or_quoted}) \s+ (?P<outtab>{_word_or_quoted}))"
            ),
            convert=partial(
                convert_captures,
                converters={"intab": _parse_text, "outtab": _parse_text},
            ),
            mutation=select_mapping,
        ),
        ("map", "pop"): CommandMeta(
            pattern=rf"((?P<verb>map) \s+ {_name_word} \s+ (?P<subverb>p(op)?) \s+ (?P<intab>{_word_or_quoted}))",
            convert=partial(
                convert_captures,
                converters={"intab": _parse_text},
            ),
            mutation=select_mapping,
        ),
    },
    mutations={("data", "append"): append_pair, ("data", "pop"): pop_pair},
)
