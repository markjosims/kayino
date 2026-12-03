"""Resolve the active normalization spec for project operations."""

from typing import TYPE_CHECKING

from kayino.models import KayinoError
from kayino.phonology.models import NormalizationSpec
from kayino.structs.names import structname

if TYPE_CHECKING:
    from kayino.project import ProjectState
from kayino.structs.query import fetch_struct


class NoActiveSpecError(KayinoError):
    """Raised when an operation requires an active normalization spec."""


def get_active_spec(state: "ProjectState") -> NormalizationSpec | None:
    """Return the selected normalization spec, if one is active."""
    if state.active_spec is None:
        return None
    return fetch_struct(
        structname(NormalizationSpec),
        "name",
        state.active_spec,
        state.phonology,
    )
