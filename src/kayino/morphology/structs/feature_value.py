"""Morphological feature values and their REPL commands"""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, Reference, StructMeta
from kayino.morphology.models import Feature, FeatureValue
from kayino.repl.captures import (
    convert_captures,
    word_cap,
)
from kayino.structs.item_hooks import unique_by

convert_partial = partial(
    convert_captures,
    converters={"index": int},
)
unique_by_partial = partial(
    unique_by,
    struct_type=FeatureValue,
    fields=("feature", "name"),
)
feature_reference = Reference(
    foreign_type=Feature,
    relations=(("feature", "name", "single"),),
)


featurevalue_meta = StructMeta(
    model=FeatureValue,
    aliases=(
        "FeatureValue",
        "FeatVal",
        "FV",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=word_cap.format(argname="feature")
            + r"\s+"
            + word_cap.format(argname="name"),
            convert=convert_partial,
        ),
        # TODO: can remove handle a bicondition like this?
        ("remove",): CommandMeta(
            pattern=word_cap.format(argname="feature")
            + r"\s+"
            + word_cap.format(argname="name"),
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
    },
    collection_checks=(unique_by_partial,),
    item_checks=(feature_reference,),
)
