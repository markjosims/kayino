"""Named stages of morphological inflection"""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import Stage
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    word_cap,
    word_or_index_arg,
)
from kayino.structs.item_hooks import unique_by

convert_partial = partial(
    convert_captures,
    converters={
        "index": int,
    },
)
unique_by_partial = partial(
    unique_by,
    struct_type=Stage,
    field="name",
)


stage_meta = StructMeta(
    model=Stage,
    aliases=("stage", "Stage"),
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
