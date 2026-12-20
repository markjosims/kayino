from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from kayino.project import ProjectState

from kayino.models import StructDependencyError
from kayino.structs.query import StructType, get_collection


def check_dependents(
    curr: object,
    state: "ProjectState",
    id_field: str,
    foreign_type: StructType,
    foreign_field: str,
    match_type: Literal[
        "equals",
        "contains",
    ],
) -> None:
    """
    Reject removal of a struct referenced by another struct.
    """
    curr_id = getattr(curr, id_field)
    if match_type == "equals":
        dependents = tuple(
            spec
            for spec in get_collection(
                state,
                foreign_type,
            )
            if curr_id == getattr(spec, foreign_field)
        )
    elif match_type == "contains":
        dependents = tuple(
            spec
            for spec in get_collection(
                state,
                foreign_type,
            )
            if curr_id in getattr(spec, foreign_field)
        )
    else:
        raise ValueError(f"Unknown match_type {match_type}")

    if dependents:
        raise StructDependencyError(
            f"{dependents} depend on existing struct {curr}, cannot remove."
        )
