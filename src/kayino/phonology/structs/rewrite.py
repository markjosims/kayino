"""Commands and field transformations for mapping normalization steps."""

from __future__ import annotations

import re
from functools import partial
from typing import TYPE_CHECKING

import pynini

from kayino.models import (
    CommandMeta,
    FstCompilationError,
    MappingConflictError,
    StructMeta,
)
from kayino.phonology.core import apply_pattern, compile_rewrite, handle_apply
from kayino.phonology.models import NormalizationSpec, Rewrite
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    parse_text,
    quoted_cap,
    string_cap,
    text_cap,
    word_cap,
    word_or_quoted_cap,
)
from kayino.structs.item_hooks import unique_by
from kayino.structs.query import fetch_struct
from kayino.structs.remove_hooks import check_dependents

if TYPE_CHECKING:
    from kayino.project import ProjectState


_mapping_pair = rf"{word_or_quoted_cap}\s+>\s+{word_or_quoted_cap}"
_mapping = rf"(?P<mapping>({_mapping_pair}\s*;\s+)*({_mapping_pair};?)?)"
_left_context = rf"(\s+L:{string_cap.format(argname='left_context')})?"
_right_context = rf"(\s+R:{string_cap.format(argname='right_context')})?"


def _parse_mapping(text: str) -> dict[str, str]:
    """Decode the mapping capture and reject repeated input strings."""
    mapping = {}
    for raw_input, raw_output in re.findall(
        _mapping_pair,
        text,
    ):
        input_string = parse_text(raw_input)
        if input_string in mapping:
            raise MappingConflictError(f"Duplicate intab: {input_string!r}")
        mapping[input_string] = parse_text(raw_output)
    return mapping


def select_rewrite(
    arguments: dict,
    state: ProjectState,
) -> tuple[Rewrite, dict]:
    """Resolve the named mapping and translate captures to a field mutation."""
    item = fetch_struct(
        state,
        Rewrite,
        "name",
        arguments["name"],
    )
    value = arguments["intab"]
    if "outtab" in arguments:
        value = (value, arguments["outtab"])
    return item, {"mapping": value}


def compile_rewrite_hook(
    kwargs: dict,
    state: ProjectState,
) -> tuple[pynini.Fst, ...]:
    rewrite = fetch_struct(
        state=state,
        struct_type=Rewrite,
        field="name",
        value=kwargs["name"],
    )
    compiled = compile_rewrite(
        phonology=state.phonology,
        rewrite=rewrite,
    )
    return compiled


def validate_rewrite_compiles(
    rewrite: Rewrite,
    state: ProjectState,
):
    breakpoint
    try:
        compile_rewrite(
            phonology=state.phonology,
            rewrite=rewrite,
        )
    except Exception as error:
        raise FstCompilationError(error) from error


unique_by_partial = partial(
    unique_by,
    struct_type=Rewrite,
    field="name",
)
check_dependents_partial = partial(
    check_dependents,
    id_field="name",
    foreign_type=NormalizationSpec,
    foreign_field="steps",
    match_type="contains",
)
convert_partial = partial(
    convert_captures,
    converters={
        "mapping": _parse_mapping,
        "index": int,
    },
)
handle_apply_partial = partial(
    handle_apply,
    compile_hook=compile_rewrite_hook,
)


rewrite_meta = StructMeta(
    model=Rewrite,
    aliases=(
        "rwr",
        "rewrite",
        "Rewrite",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="name")
            + r"\s+"
            + _mapping
            + _left_context
            + _right_context,
            convert=convert_partial,
        ),
        ("remove",): CommandMeta(
            pattern=rf"({word_cap.format(argname='name')}|{index_cap.format(argname='index')})",
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
        ("append",): CommandMeta(
            pattern=(
                "("
                + word_cap.format(argname="name")
                + rf"\s+ (?P<intab>{word_or_quoted_cap}) \s+>\s+ (?P<outtab>{word_or_quoted_cap}))"
            ),
            convert=convert_partial,
            mutation=select_rewrite,
        ),
        ("pop",): CommandMeta(
            pattern=rf"({word_cap.format(argname='name')}  \s+ (?P<intab>{word_or_quoted_cap}))",
            convert=convert_partial,
            mutation=select_rewrite,
        ),
        ("apply",): CommandMeta(
            pattern=apply_pattern,
            convert=convert_partial,
            handler=handle_apply_partial,
        ),
    },
    collection_checks=(unique_by_partial,),
    removal_checks=(check_dependents_partial,),
    item_checks=(validate_rewrite_compiles,),
)
