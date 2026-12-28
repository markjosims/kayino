from __future__ import annotations

from typing import TYPE_CHECKING

import pynini
from pynini.lib.paradigms import prefix, suffix

from kayino.morphology.models import (
    FeatureMarker,
    MarkerStep,
    MultiFeatureMarker,
    Prefix,
    PrincipalPart,
    Rule,
    SimpleFeatureMarker,
    Suffix,
    Suppletion,
)
from kayino.phonology.acceptor import byte_star, fsa
from kayino.phonology.core import compile_rewrite
from kayino.phonology.models import Rewrite
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


def compile_markerstep(
    markerstep: MarkerStep,
    state: ProjectState,
) -> tuple[pynini.Fst, ...]:
    if isinstance(markerstep, Prefix):
        marker_fsa = fsa(
            text=markerstep.value,
            phonology=state.phonology,
        )
        fst_array = (
            prefix(
                marker_fsa,
                byte_star(),
            ),
        )
    elif isinstance(markerstep, Suffix):
        marker_fsa = fsa(
            text=markerstep.value,
            phonology=state.phonology,
        )
        fst_array = (
            suffix(
                marker_fsa,
                byte_star(),
            ),
        )
    elif isinstance(markerstep, Rule):
        fst_array = []
        for rewrite_name in markerstep.value:
            rewrite = fetch_struct(
                state=state,
                struct_type=Rewrite,
                field="name",
                value=rewrite_name,
            )
            compiled = compile_rewrite(
                rewrite=rewrite,
                phonology=state.phonology,
            )
            fst_array.extend(compiled)
        fst_array = tuple(fst_array)
    elif isinstance(markerstep, Suppletion):
        marker_fsa = fsa(
            text=markerstep.value,
            phonology=state.phonology,
        )

        fst_array = pynini.cross(
            byte_star(),
            marker_fsa,
        )
    elif isinstance(markerstep, PrincipalPart):
        raise NotImplementedError

    return fst_array


def compile_marker(
    marker: FeatureMarker,
    state: ProjectState,
) -> tuple[pynini.Fst, ...]:
    fst_array = []
    markerstep_array = []
    for marker_name in marker.marker_names:
        markerstep = fetch_struct(
            state=state,
            struct_type=MarkerStep,
            field="name",
            value=marker_name,
        )
        markerstep_array.append(markerstep)

    stage_order = tuple(stage.name for stage in state.morphology.stage)
    sorted_markersteps = sorted(
        markerstep_array, key=lambda markerstep: stage_order.index(markerstep.stage)
    )
    for markerstep in sorted_markersteps:
        fst_array.extend(
            compile_markerstep(
                markerstep=markerstep,
                state=state,
            )
        )
    return tuple(fst_array)
