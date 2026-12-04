"""Commands and shared validation for normalization steps."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from kayino.models import CommandMeta, StructDependencyError, StructMeta
from kayino.phonology.models import NormalizationSpec, NormStep
from kayino.repl.captures import convert_captures, index, word
from kayino.structs.add_hooks import unique_by
from kayino.structs.query import get_collection

if TYPE_CHECKING:
    from kayino.project import ProjectState


def check_dependents(
    step: NormStep,
    state: ProjectState,
) -> None:
    """Reject removal of a step referenced by a normalization spec."""
    # TODO: should eventually refactor into a general-purpose remove hook
    dependents = tuple(
        spec
        for spec in get_collection(
            state,
            NormalizationSpec,
        )
        if step.name in spec.steps
    )
    if dependents:
        raise StructDependencyError(
            f"{dependents} depend on existing struct {step}, cannot remove."
        )


norm_step_meta = StructMeta(
    model=NormStep,
    aliases=("step", "stp", "NormStep"),
    commands={
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(
            pattern=rf"({word.format(argname='name')}|{index.format(argname='index')})",
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
    },
    collection_checks=(
        partial(
            unique_by,
            struct_type=NormStep,
            field="name",
        ),
    ),
    removal_checks=(check_dependents,),
)
