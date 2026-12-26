"""Struct metas for rule markers."""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import (
    FeatureMarker,
    MarkerStep,
    MultiFeatureMarker,
    Rule,
)
from kayino.phonology.models import Rewrite
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    word_cap,
    wordlist_cap,
)
from kayino.structs.item_hooks import unique_by, validate_references
from kayino.structs.remove_hooks import check_dependents

convert_partial = partial(
    convert_captures,
    converters={
        "index": int,
        "value": str.split,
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
validate_references_partial = partial(
    validate_references,
    reference_field="value",
    reference_type="array",
    foreign_type=Rewrite,
    foreign_id_field="name",
)
rule_meta = StructMeta(
    model=Rule,
    aliases=(
        "Rule",
        "rule",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="name")
            + r"\s+"
            + wordlist_cap.format(argname="value")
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
    item_checks=(validate_references_partial,),
    collection_checks=(unique_by_partial,),
    removal_checks=(
        check_dependent_markers,
        check_dependents_multi_markers,
    ),
)
