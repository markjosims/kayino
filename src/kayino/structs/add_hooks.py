from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kayino.project import ProjectState

from kayino.models import DuplicateStructError, KayinoError
from kayino.structs.query import StructType, get_collection


def unique_by(state: "ProjectState", *, struct_type: StructType, field: str) -> None:
    """Reject repeated field values in the selected candidate collection.

    Bind the collection type and field at registration. The engine supplies
    the candidate project at invocation.
    """
    values = [
        getattr(item, field)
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


def nonempty_string(item: object, state: "ProjectState") -> None:
    """Reject an item with an empty string before it is registered."""
    if not item.string:
        raise KayinoError("Token cannot be empty")
