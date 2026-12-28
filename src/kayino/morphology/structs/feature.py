"""Morphological features and their REPL commands"""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import Feature
from kayino.repl.captures import (
    convert_captures,
    word_cap,
    word_or_index_arg,
)
from kayino.structs.item_hooks import unique_by

convert_partial = partial(
    convert_captures,
    converters={"index": int},
)
unique_by_partial = partial(
    unique_by,
    struct_type=Feature,
    field="name",
)


feature_meta = StructMeta(
    model=Feature,
    aliases=("Feat", "Feature"),
    commands={
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="name"),
            convert=convert_partial,
        ),
        ("remove",): CommandMeta(
            pattern=word_or_index_arg,
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
    },
    collection_checks=(unique_by_partial,),
)
