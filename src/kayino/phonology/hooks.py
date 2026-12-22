"""Assemble the phonology struct definitions."""

from typing import TYPE_CHECKING

from frozendict import frozendict

from kayino.models import FsaCompilationError
from kayino.phonology.acceptor import fsa

if TYPE_CHECKING:
    from kayino.project import ProjectState


def validate_pattern(
    struct: object,
    state: "ProjectState",
    validated_field: str = "value",
) -> None:
    """Require the value to compile with the project's symbol inventory."""
    to_validate = getattr(struct, validated_field)
    if isinstance(to_validate, str):
        try:
            fsa(
                to_validate,
                state.phonology,
            )
        except Exception as error:
            raise FsaCompilationError(
                f"Pattern string {to_validate} could not be compiled to an FSA: {error}"
            ) from error
    elif isinstance(to_validate, frozendict):
        for key, value in to_validate.items():
            try:
                fsa(
                    key,
                    state.phonology,
                )
            except Exception as error:
                raise FsaCompilationError(
                    f"Pattern string {key} could not be compiled to an FSA: {error}"
                ) from error

            try:
                fsa(
                    value,
                    state.phonology,
                )
            except Exception as error:
                raise FsaCompilationError(
                    f"Pattern string {value} could not be compiled to an FSA: {error}"
                ) from error
    elif isinstance(to_validate, tuple):
        for item in to_validate:
            try:
                fsa(
                    item,
                    state.phonology,
                )
            except Exception as error:
                raise FsaCompilationError(
                    f"Pattern string {value} could not be compiled to an FSA: {error}"
                ) from error
    else:
        raise TypeError(f"Cannot validate FSAs for data type {type(to_validate)}")
