"""Morphological features and their REPL commands"""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import (
    Feature,
    FeatureMarker,
    MultiFeatureMarker,
)
from kayino.repl.captures import (
    convert_captures,
    index,
    word,
    wordlist,
)
from kayino.structs.add_hooks import unique_by
from kayino.structs.remove_hooks import check_dependents

convert_partial = partial(
    convert_captures,
    converters={
        "values": str.split,
        "index": int,
    },
)
unique_by_partial = partial(
    unique_by,
    struct_type=Feature,
    field="name",
)
check_dependent_markers = partial(
    check_dependents,
    id_field="name",
    foreign_type=FeatureMarker,
    foreign_field="feature_name",
    match_type="equals",
)
check_dependents_multi_markers = partial(
    check_dependents,
    id_field="name",
    foreign_type=MultiFeatureMarker,
    foreign_field="feature_values",
    match_type="contains",
)

feature_meta = StructMeta(
    model=Feature,
    aliases=("feat", "Feature"),
    commands={
        ("add",): CommandMeta(
            pattern=rf"{word.format(argname='name')} \s+ {wordlist.format(argname='values')}",
            convert=convert_partial,
        ),
        ("remove",): CommandMeta(
            pattern=rf"({word.format(argname='name')}|{index.format(argname='index')})",
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
    },
    collection_checks=(unique_by_partial,),
    removal_checks=(
        check_dependent_markers,
        check_dependents_multi_markers,
    ),
)
