from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING

import pynini
from pynini.lib.paradigms import prefix, suffix

from kayino.constants import PYNINI_BOS, PYNINI_EOS
from kayino.morphology.models import (
    FeatureMarker,
    MarkerStep,
    MultiFeatureMarker,
    MultiFeatureMarkerSet,
    Prefix,
    PrincipalPart,
    Rule,
    SimpleFeatureMarker,
    SimpleFeatureMarkerSet,
    Suffix,
    Suppletion,
)
from kayino.morphology.shared import stringify_feature_vec
from kayino.phonology.acceptor import fsa, sigma_star
from kayino.phonology.core import compile_rewrite
from kayino.phonology.models import Rewrite
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


def compile_markerstep(
    markerstep: MarkerStep,
    state: ProjectState,
    principal_part_map: Mapping[str, Mapping[str, str]] | None = None,
) -> tuple[pynini.Fst, ...]:
    """Compile a marker step against the project's current symbol inventory."""
    if isinstance(markerstep, Prefix):
        marker_fsa = fsa(
            text=markerstep.value,
            symbols=state.symbol,
        )
        fst_array = (
            prefix(
                marker_fsa,
                sigma_star(state.symbol),
            ),
        )
    elif isinstance(markerstep, Suffix):
        marker_fsa = fsa(
            text=markerstep.value,
            symbols=state.symbol,
        )
        fst_array = (
            suffix(
                marker_fsa,
                sigma_star(state.symbol),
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
                symbols=state.symbol,
            )
            fst_array.extend(compiled)
        fst_array = tuple(fst_array)
    elif isinstance(markerstep, Suppletion):
        marker_fsa = fsa(
            text=markerstep.value,
            symbols=state.symbol,
        )

        compiled = pynini.cross(
            sigma_star(state.symbol),
            marker_fsa,
        )
        fst_array = (compiled,)
    elif isinstance(markerstep, PrincipalPart):
        if not principal_part_map:
            raise ValueError(
                f"Cannot compile PrincipalPart {markerstep} "
                "without a principal part map provided"
            )
        current_map = principal_part_map[markerstep.value]
        principal_part_rewrite = Rewrite(
            mapping=current_map,
            left_context=PYNINI_BOS,
            right_context=PYNINI_EOS,
        )
        fst_array = compile_rewrite(
            rewrite=principal_part_rewrite,
            symbols=state.symbol,
        )

    return fst_array


def compile_marker(
    marker: FeatureMarker,
    state: ProjectState,
) -> tuple[pynini.Fst, ...]:
    """Compile a marker in stage order, preserving step order within each stage."""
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

    stage_order = tuple(stage.name for stage in state.stage)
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


def compile_marker_set(
    marker_set: SimpleFeatureMarkerSet | MultiFeatureMarkerSet,
    state: ProjectState,
) -> dict[str, tuple[pynini.Fst, ...]]:
    """Compile the set's markers under their formatted feature vectors."""
    marker_type = (
        SimpleFeatureMarker
        if isinstance(
            marker_set,
            SimpleFeatureMarkerSet,
        )
        else MultiFeatureMarker
    )
    fst_map = {}
    for name in marker_set.feature_markers:
        marker = fetch_struct(
            state,
            marker_type,
            "name",
            name,
        )
        if isinstance(
            marker,
            SimpleFeatureMarker,
        ):
            feature_str = stringify_feature_vec(
                feature_name=marker.feature_name,
                feature_value=marker.feature_value,
            )
        else:
            feature_str = stringify_feature_vec(feature_vec=marker.feature_values)
        fst_map[feature_str] = compile_marker(
            marker,
            state,
        )
    return fst_map


apply_compilers = {
    MarkerStep: compile_markerstep,
    FeatureMarker: compile_marker,
    SimpleFeatureMarkerSet: compile_marker_set,
    MultiFeatureMarkerSet: compile_marker_set,
}
