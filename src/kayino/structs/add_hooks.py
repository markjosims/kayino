from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kayino.project import ProjectState

from kayino.models import DuplicateStructError, KayinoError
from kayino.structs.query import StructType, get_collection


def unique_by(state: "ProjectState", *, struct_type: StructType, field: str) -> None:
    """Reject repeated field values in the selected candidate collection.

    Bind the registry, collection type and field when registering the hook;
    the project passed at invocation is the candidate, not a captured snapshot.
    """
    values = [
        getattr(item, field)
        for item in get_collection(
            state,
            struct_type,
        )
    ]
    if len(values) != len(set(values)):
        raise DuplicateStructError(f"Duplicate {field}: {values[-1]!r}")


def nonempty_string(item: object, state: "ProjectState") -> None:
    """Reject an item with an empty string before it is registered."""
    if not item.string:
        raise KayinoError("Token cannot be empty")
