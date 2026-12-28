"""Commands applying to all types of MarkerStep"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from prompt_toolkit.formatted_text import FormattedText

from kayino.models import (
    CommandMeta,
    FstCompilationError,
    Reference,
    StructMeta,
    StructType,
)
from kayino.morphology.core import compile_markerstep
from kayino.morphology.models import (
    MarkerStep,
    Stage,
)
from kayino.phonology.core import apply_pattern, handle_apply
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    word_cap,
    word_or_index_arg,
)
from kayino.structs.item_hooks import unique_by
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


def compile_markerstep_hook(
    kwargs: dict[str, str],
    state: ProjectState,
    marker_type: StructType = MarkerStep,
) -> tuple[FormattedText | str, ProjectState]:
    markerstep = fetch_struct(
        state=state,
        struct_type=marker_type,
        field="name",
        value=kwargs["name"],
    )
    compiled = compile_markerstep(
        markerstep=markerstep,
        state=state,
    )
    return compiled


def validate_markerstep_compiles(
    markerstep: MarkerStep,
    state: ProjectState,
):
    try:
        compile_markerstep(
            markerstep=markerstep,
            state=state,
        )
    except Exception as error:
        raise FstCompilationError from error


convert_partial = partial(
    convert_captures,
    converters={
        "values": str.split,
        "index": int,
    },
)
unique_by_partial = partial(
    unique_by,
    struct_type=MarkerStep,
    field="name",
)

stage_reference = Reference(
    foreign_type=Stage,
    relations=(("stage", "name", "single"),),
)
handle_apply_partial = partial(
    handle_apply,
    compile_hook=compile_markerstep_hook,
)

markerstep_meta = StructMeta(
    model=MarkerStep,
    aliases=("mstep", "MarkerStep"),
    commands={
        ("remove",): CommandMeta(
            pattern=word_or_index_arg,
            convert=convert_partial,
        ),
        ("list",): CommandMeta(),
        ("apply",): CommandMeta(
            pattern=apply_pattern,
            convert=convert_partial,
            handler=handle_apply_partial,
        ),
    },
    collection_checks=(unique_by_partial,),
    item_checks=(stage_reference,),
)
