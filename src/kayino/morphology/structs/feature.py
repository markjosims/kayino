"""Morphological features and their REPL commands"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import (
    Feature,
    FeatureMarker,
    MultiFeatureMarker,
)
from kayino.phonology.models import Token
from kayino.repl.captures import (
    convert_captures,
    index,
    word,
    wordlist,
)
from kayino.structs.engine import add, remove
from kayino.structs.item_hooks import unique_by
from kayino.structs.names import structname
from kayino.structs.query import fetch_struct
from kayino.structs.remove_hooks import check_dependents

if TYPE_CHECKING:
    from kayino.project import ProjectState


def add_feature_symbols(feature: Feature, state: ProjectState):
    for value_str in feature.values:
        feature_value_str = f"[{feature.name}={value_str}]"
        token, state = add(
            Token,
            fields={
                "string": feature_value_str,
            },
        )
    return feature, state


def remove_feature_symbols(feature: Feature, state: ProjectState):
    for value_str in feature.values:
        feature_value_str = f"[{feature.name}={value_str}]"
        feature_value_token = fetch_struct(
            struct_type_name=structname(Token),
            field="string",
            value=feature_value_str,
            registry=state.morphology,
        )
        token, state = remove(
            Token,
            fields={
                "string": feature_value_str,
            },
        )
    return feature, state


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
