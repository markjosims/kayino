"""Struct metas for feature and multi feature markers."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

import pynini

from kayino.models import CommandMeta, Reference, StructMeta, StructType
from kayino.morphology.core import compile_marker
from kayino.morphology.models import (
    Feature,
    FeatureMarker,
    FeatureValue,
    MarkerStep,
    MultiFeatureMarker,
    SimpleFeatureMarker,
)
from kayino.morphology.shared import parse_featvec
from kayino.phonology.core import apply_pattern, handle_apply
from kayino.repl.captures import (
    convert_captures,
    featval_arg,
    featvec_cap,
    word_cap,
    word_or_index_arg,
    wordlist_cap,
)
from kayino.structs.item_hooks import unique_by
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


def compile_featuremarker_hook(
    kwargs: dict[str, str],
    state: ProjectState,
    marker_type: StructType = FeatureMarker,
) -> tuple[pynini.Fst, ...]:
    marker = fetch_struct(
        state=state,
        struct_type=marker_type,
        field="name",
        value=kwargs["name"],
    )
    compiled = compile_marker(
        marker=marker,
        state=state,
    )
    return compiled


convert_partial = partial(
    convert_captures,
    converters={
        "index": int,
        "marker_names": str.split,
        "feature_values": parse_featvec,
    },
)
unique_by_partial = partial(
    unique_by,
    struct_type=FeatureMarker,
    field="name",
)
markerstep_reference = Reference(
    foreign_type=MarkerStep,
    relations=(("marker_names", "name", "array"),),
)
handle_apply_partial = partial(
    handle_apply,
    compile_hook=compile_featuremarker_hook,
)

featuremarker_meta = StructMeta(
    model=FeatureMarker,
    aliases=(
        "FeatureMarker",
        "FeatMarker",
        "FeatMark",
        "FM",
    ),
    commands={
        ("list",): CommandMeta(),
        ("apply",): CommandMeta(
            pattern=apply_pattern,
            convert=convert_partial,
            handler=handle_apply_partial,
        ),
    },
    collection_checks=(unique_by_partial,),
    item_checks=(markerstep_reference,),
)

shared_commands = {
    ("remove",): CommandMeta(
        pattern=word_or_index_arg,
        convert=convert_partial,
    ),
    ("list",): CommandMeta(),
}

sfm_feature_reference = Reference(
    foreign_type=Feature,
    relations=(("feature_name", "name", "single"),),
)
sfm_feature_value_reference = Reference(
    foreign_type=FeatureValue,
    relations=(
        ("feature_value", "name", "single"),
        ("feature_name", "feature", "single"),
    ),
)

simplefeaturemarker_meta = StructMeta(
    model=SimpleFeatureMarker,
    aliases=(
        "SimpleFeatureMarker",
        "SimpleFeatMarker",
        "SFM",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="name")
            + r"\s+"
            + featval_arg
            + r"\s+"
            + wordlist_cap.format(argname="marker_names"),
            convert=convert_partial,
        ),
        **shared_commands,
    },
    item_checks=(
        sfm_feature_reference,
        sfm_feature_value_reference,
    ),
)


mfm_feature_reference = Reference(
    foreign_type=Feature,
    relations=(("feature_values", "name", "array"),),
)
mfm_feature_value_reference = Reference(
    foreign_type=FeatureValue,
    relations=(("feature_values", ("feature", "name"), "map"),),
)

multifeaturemarker_meta = StructMeta(
    model=MultiFeatureMarker,
    aliases=(
        "MultiFeatureMarker",
        "MultiFeatMarker",
        "MFM",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="name")
            + r"\s+"
            + featvec_cap.format(argname="feature_values")
            + r"\s+"
            + wordlist_cap.format(argname="marker_names"),
            convert=convert_partial,
        ),
        **shared_commands,
    },
    item_checks=(
        sfm_feature_reference,
        sfm_feature_value_reference,
    ),
)
