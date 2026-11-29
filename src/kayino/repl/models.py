from kayino.models import KayinoError, NormalizationSpec
from kayino.project import ProjectState
from kayino.structs.legacy import fetch_struct

ReplState = ProjectState


class NoActiveSpecError(KayinoError):
    """Raised when an operation requires an active normalization spec."""


def get_active_spec(state: ReplState) -> NormalizationSpec | None:
    """Return the selected normalization spec, if one is active."""
    if state.active_spec is None:
        return None
    return fetch_struct("NormalizationSpec", "name", state.active_spec, state.phonology)
