"""Corpus text commands with optional ordinary source provenance."""

from __future__ import annotations

import functools
from functools import partial
from typing import TYPE_CHECKING

from kayino.corpus.models import AudioRecord, TextRecord
from kayino.models import CommandMeta, StructDependencyError, StructMeta
from kayino.repl.captures import convert_captures, index_cap, parse_text, text_cap
from kayino.structs.item_hooks import unique_by
from kayino.structs.query import get_collection
from kayino.structs.remove_hooks import check_dependents

if TYPE_CHECKING:
    from kayino.project import ProjectState


def success(item: TextRecord) -> str:
    """Describe the new record's size."""
    return f"Added text ({len(item.string)} characters)"


check_dependents_partial = functools.partial(
    check_dependents,
    id_field="_id",
    foreign_type=AudioRecord,
    foreign_field="text_id",
    match_type="contains",
)
convert_partial = partial(
    convert_captures,
    converters={"string": parse_text},
)
unique_by_partial = partial(
    unique_by,
    struct_type=TextRecord,
    field="string",
)

text_meta = StructMeta(
    model=TextRecord,
    aliases=(
        "Text",
        "TextRecord",
        "textrecord",
        "text",
        "txt",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=text_cap.format(argname="string"),
            convert=convert_partial,
            success=success,
        ),
        ("remove",): CommandMeta(
            pattern=index_cap.format(argname="index"),
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
    },
    removal_checks=(check_dependents_partial,),
    collection_checks=(unique_by_partial,),
)
