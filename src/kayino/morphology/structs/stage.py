"""Named stages of morphological inflection"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from kayino.models import CommandMeta, StructMeta
from kayino.morphology.models import (
    MarkerStep,
    Stage,
)
from kayino.repl.captures import (
    convert_captures,
    index,
    text,
    word,
    wordlist,
)
from kayino.structs.item_hooks import unique_by
from kayino.structs.remove_hooks import check_dependents

if TYPE_CHECKING:
    from kayino.project import ProjectState


convert_partial = partial(
    convert_captures,
    converters={
        "index": int,
    },
)
unique_by_partial = partial(
    unique_by,
    struct_type=Stage,
    field="name",
)
check_dependent_markersteps = partial(
    check_dependents,
    id_field="name",
    foreign_type=MarkerStep,
    foreign_field="stage",
    match_type="equals",
)


stage_meta = StructMeta(
    model=Stage,
    aliases=("stage", "Stage"),
    commands={
        ("add",): CommandMeta(
            pattern=rf"{word.format(argname='name')} \s+ {text.format(argname='description')}",
            convert=convert_partial,
        ),
        ("remove",): CommandMeta(
            pattern=rf"({word.format(argname='name')}|{index.format(argname='index')})",
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
    },
    collection_checks=(unique_by_partial,),
    removal_checks=(check_dependent_markersteps,),
)
