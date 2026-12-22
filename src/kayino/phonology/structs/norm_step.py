"""Commands and shared validation for normalization steps."""

from __future__ import annotations

from functools import partial

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import NormalizationSpec, NormStep
from kayino.repl.captures import convert_captures, index, word
from kayino.structs.item_hooks import unique_by
from kayino.structs.remove_hooks import check_dependents

convert_partial = partial(
    convert_captures,
    converters={"index": int},
)
unique_by_partial = partial(
    unique_by,
    struct_type=NormStep,
    field="name",
)
check_dependents_partial = partial(
    check_dependents,
    id_field="name",
    foreign_type=NormalizationSpec,
    foreign_field="steps",
    match_type="contains",
)

norm_step_meta = StructMeta(
    model=NormStep,
    aliases=("step", "stp", "NormStep"),
    commands={
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({word.format(argname='name')}|{index.format(argname='index')})",
            convert=convert_partial,
        ),
    },
    collection_checks=(unique_by_partial,),
    removal_checks=(check_dependents_partial,),
)
