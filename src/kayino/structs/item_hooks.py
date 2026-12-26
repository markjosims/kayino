from __future__ import annotations

from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from kayino.project import ProjectState

from kayino.models import DuplicateStructError, StructNotFoundError
from kayino.structs.query import StructType, fetch_struct, get_collection


def validate_references(
    current: object,
    state: ProjectState,
    reference_field: str,
    reference_type: Literal["single", "array"],
    foreign_type: StructType,
    foreign_id_field: str,
) -> None:
    """Require every referenced struct to exist in the project state."""
    reference_value = getattr(current, reference_field)
    if reference_type == "array":
        for name in reference_value:
            fetch_struct(
                state,
                foreign_type,
                foreign_id_field,
                name,
            )
    else:
        fetch_struct(
            state,
            foreign_type,
            foreign_id_field,
            reference_value,
        )


def unique_by(
    state: "ProjectState",
    *,
    struct_type: StructType,
    field: str | None = None,
    fields: tuple[str, ...] | None = None,
) -> None:
    """
    Reject repeated field values in the selected candidate collection.

    Bind the collection type and field at registration. The engine supplies
    the candidate project at invocation.
    """
    if field is not None:
        values = [
            getattr(item, field)
            for item in get_collection(
                state,
                struct_type,
            )
        ]
    else:
        values = [
            tuple(getattr(item, field) for field in fields)
            for item in get_collection(
                state,
                struct_type,
            )
        ]
    seen = set()
    for value in values:
        if value in seen:
            raise DuplicateStructError(f"Duplicate {field}: {value!r}")
        seen.add(value)


def index_to_id(
    state: "ProjectState",
    *,
    index: int,
    foreign_type: StructType,
    id_field: str,
) -> str | int:
    foreign_structs = get_collection(state, foreign_type)
    if len(foreign_structs) <= index:
        raise StructNotFoundError(
            f"Index {index} out of range: only {len(foreign_structs)} {foreign_type} present"
        )
    foreign = foreign_structs[index]
    id_value = getattr(foreign, id_field)
    if not isinstance(id_value, (int, str)):
        raise ValueError(
            f"Id field must be str or int, got {type(id_value)} {id_value=}"
        )
    return id_value
