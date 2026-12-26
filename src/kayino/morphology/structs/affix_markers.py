"""Struct metas for prefix and suffix markers."""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import (
    FeatureMarker,
    MarkerStep,
    MultiFeatureMarker,
    Prefix,
    Suffix,
)
from kayino.phonology.hooks import validate_pattern
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    word_cap,
)
from kayino.structs.item_hooks import unique_by
from kayino.structs.remove_hooks import check_dependents

convert_partial = partial(
    convert_captures,
    converters={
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

affix_meta_kwargs = {
    "commands": {
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="name")
            + r"\s+"
            + word_cap.format(argname="value")
            + r"\s+"
            + "stage:"
            + word_cap.format(argname="stage"),
            convert=convert_partial,
        ),
        ("remove",): CommandMeta(
            pattern=rf"({word_cap.format(argname='name')}|{index_cap.format(argname='index')})",
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
    },
    "item_checks": (validate_pattern,),
    "collection_checks": (unique_by_partial,),
    "removal_checks": (
        check_dependent_markers,
        check_dependents_multi_markers,
    ),
}

prefix_meta = StructMeta(
    model=Prefix,
    aliases=(
        "Prefix",
        "pre",
        "prefix",
    ),
    **affix_meta_kwargs,
)
suffix_meta = StructMeta(
    model=Suffix,
    aliases=(
        "Suffix",
        "suf",
        "suffix",
    ),
    **affix_meta_kwargs,
)
