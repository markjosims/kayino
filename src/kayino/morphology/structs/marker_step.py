"""Commands applying to all types of MarkerStep"""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import (
    FeatureMarker,
    MarkerStep,
    MultiFeatureMarker,
)
from kayino.repl.captures import (
    convert_captures,
    index,
    word,
)
from kayino.structs.item_hooks import unique_by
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
    struct_type=MarkerStep,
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

markerstep_meta = StructMeta(
    model=MarkerStep,
    aliases=("mstep", "MarkerStep"),
    commands={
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
