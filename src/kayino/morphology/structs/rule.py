"""Struct metas for rule markers."""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, Reference, StructMeta
from kayino.morphology.models import Rule
from kayino.phonology.models import Rewrite
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    word_cap,
    word_or_index_arg,
    wordlist_cap,
)

rewrite_reference = Reference(
    relations=(("value", "name", "array"),),
    foreign_type=Rewrite,
)
convert_partial = partial(
    convert_captures,
    converters={
        "index": int,
        "value": str.split,
    },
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
            pattern=word_or_index_arg,
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
    },
    item_checks=(rewrite_reference,),
)
