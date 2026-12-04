from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kayino.project import ProjectState

from kayino.models import DuplicateStructError, KayinoError, StructNotFoundError
from kayino.structs.query import StructType, fetch_struct, get_collection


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


def nonempty_string(item: object, state: "ProjectState") -> None:
    """Reject an item with an empty string before it is registered."""
    if not item.string:
        raise KayinoError("Token cannot be empty")
