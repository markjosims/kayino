from __future__ import annotations

from typing import TYPE_CHECKING

from kayino.models import KayinoError

if TYPE_CHECKING:
    from kayino.project import ProjectState


def retrieve_text(
    kwargs: dict,
    state: ProjectState,
) -> str:
    """Resolve a zero-based corpus index or return the literal input."""
    input_str = kwargs.get(
        "text",
        None,
    )
    if input_str is None:
        i = kwargs["index"]
        if i >= len(state.corpus.textrecord):
            raise KayinoError(f"Text index {i} does not exist")
        text = state.corpus.textrecord[i]
        input_str = text.string
    return input_str
