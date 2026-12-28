"""Struct metas for simple feature marker set."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

import pynini
from frozendict import frozendict

from kayino.models import CommandMeta, Reference, StructMeta
from kayino.morphology.core import compile_marker
from kayino.morphology.models import (
    SimpleFeatureMarker,
    SimpleFeatureMarkerSet,
)
from kayino.morphology.shared import stringify_feature_vec
from kayino.phonology.core import apply_pattern, handle_apply
from kayino.repl.captures import (
    convert_captures,
    featval_arg,
    word_cap,
    word_or_index_arg,
    wordlist_cap,
)
from kayino.structs.item_hooks import unique_by
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


def compile_sfmset_hook(
    kwargs: dict[str, str],
    state: ProjectState,
) -> dict[str, tuple[pynini.Fst, ...]]:
    markerset = fetch_struct(
        state=state,
        struct_type=SimpleFeatureMarkerSet,
        field="name",
        value=kwargs["name"],
    )
    fst_map = {}
    for marker_name in markerset.feature_markers:
        marker = fetch_struct(
            state=state,
            struct_type=SimpleFeatureMarker,
            field="name",
            value=marker_name,
        )
        compiled = compile_marker(
            marker=marker,
            state=state,
        )
        feature_str = stringify_feature_vec(
            feature_name=marker.feature_name,
            feature_value=marker.feature_value,
        )
        fst_map[feature_str] = compiled
    return fst_map


convert_partial = partial(
    convert_captures,
    converters={
        "index": int,
        "feature_markers": str.split,
    },
)
unique_by_partial = partial(
    unique_by,
    struct_type=SimpleFeatureMarkerSet,
    field="name",
)
markerstep_reference = Reference(
    foreign_type=SimpleFeatureMarker,
    relations=(
        (
            "feature_markers",
            ("name", frozendict({"feature": "feature_name"})),
            "array",
        ),
    ),
)
handle_apply_partial = partial(
    handle_apply,
    compile_hook=compile_sfmset_hook,
)

sfmset_meta = StructMeta(
    model=SimpleFeatureMarkerSet,
    aliases=(
        "SimpleFeatureMarkerSet",
        "SFMSet",
        "SFMS",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="name")
            + r"\s+"
            + word_cap.format(argname="feature")
            + r"\s+"
            + wordlist_cap.format(argname="feature_markers"),
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
        ("apply",): CommandMeta(
            pattern=apply_pattern,
            convert=convert_partial,
            handler=handle_apply_partial,
        ),
        ("remove",): CommandMeta(
            pattern=word_or_index_arg,
            convert=convert_partial,
        ),
    },
    collection_checks=(unique_by_partial,),
    item_checks=(markerstep_reference,),
)
