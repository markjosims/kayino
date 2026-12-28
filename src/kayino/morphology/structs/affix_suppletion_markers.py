"""Struct metas for prefix and suffix markers."""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import (
    MarkerStep,
    MultiFeatureMarker,
    Prefix,
    SimpleFeatureMarker,
    Suffix,
    Suppletion,
)
from kayino.phonology.hooks import validate_pattern
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    word_cap,
    word_or_index_arg,
)

convert_partial = partial(
    convert_captures,
    converters={
        "index": int,
    },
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
            pattern=word_or_index_arg,
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
    },
    "item_checks": (validate_pattern,),
}

prefix_meta = StructMeta(
    model=Prefix,
    aliases=(
        "Prefix",
        "Pre",
    ),
    **affix_meta_kwargs,
)
suffix_meta = StructMeta(
    model=Suffix,
    aliases=(
        "Suffix",
        "Suff",
        "Suf",
    ),
    **affix_meta_kwargs,
)
suppletion_meta = StructMeta(
    model=Suppletion,
    aliases=(
        "Suppletion",
        "Supp",
    ),
    **affix_meta_kwargs,
)
