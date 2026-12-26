"""Commands applying to all types of MarkerStep"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from prompt_toolkit.formatted_text import FormattedText

from kayino.models import CommandMeta, FstCompilationError, StructMeta, StructType
from kayino.morphology.core import compile_markerstep
from kayino.morphology.models import (
    FeatureMarker,
    MarkerStep,
    MultiFeatureMarker,
    Stage,
)
from kayino.phonology.core import apply_pattern, handle_apply
from kayino.repl.captures import (
    convert_captures,
    index_cap,
    word_cap,
)
from kayino.structs.item_hooks import unique_by, validate_references
from kayino.structs.query import fetch_struct
from kayino.structs.remove_hooks import check_dependents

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
    reference_field="stage",
    reference_type="single",
    foreign_type=Stage,
    foreign_id_field="name",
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
            pattern=rf"({word_cap.format(argname='name')}|{index_cap.format(argname='index')})",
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
    removal_checks=(
        check_dependent_markers,
        check_dependents_multi_markers,
    ),
    item_checks=(validate_references_partial,),
)
