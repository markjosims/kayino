from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from attrs import frozen

if TYPE_CHECKING:
    from kayino.project import ProjectState

from kayino.models import DuplicateStructError, Reference, StructNotFoundError
from kayino.structs.query import StructType, fetch_struct, get_collection


def validate_references(
    current: object,
    state: ProjectState,
    reference: Reference,
) -> None:
    """Require every referenced struct to exist in the project state."""
    if len(reference.relations) == 1:
        curr_field, foreign_field, relation_type = reference.relations[0]
        curr_value = getattr(current, curr_field)
        if relation_type == "array":
            if type(foreign_field) is str:
                for name in curr_value:
                    fetch_struct(
                        state=state,
                        struct_type=reference.foreign_type,
                        field=foreign_field,
                        value=name,
                    )
            elif type(foreign_field) is tuple:
                foreign_field, field_map_keys = foreign_field
                for name in curr_value:
                    field_map = {}
                    for curr_key, foreign_key in field_map_keys.items():
                        field_map[foreign_key] = getattr(
                            current,
                            curr_key,
                        )
                    field_map[foreign_field] = name
                    fetch_struct(
                        state=state,
                        struct_type=reference.foreign_type,
                        field_map=field_map,
                    )
            else:
                raise ValueError(f"Expected str or tuple, got {type(foreign_field)=}")
        elif relation_type == "single":
            fetch_struct(
                state=state,
                struct_type=reference.foreign_type,
                field=foreign_field,
                value=curr_value,
            )
        elif relation_type == "map":
            key_field, value_field = foreign_field
            for key, value in curr_value.items():
                field_map = {
                    key_field: key,
                    value_field: value,
                }
                fetch_struct(
                    state=state,
                    struct_type=reference.foreign_type,
                    field_map=field_map,
                )
        else:
            raise ValueError(f"Unknown {relation_type=}")
        return

    if not all(
        relation_type == "single" for _, _, relation_type in reference.relations
    ):
        raise ValueError(
            "Only `single` relation types are allowed if field relations are passed."
        )

    candidates = None
    for curr_field, foreign_field, relation_type in reference.relations:
        curr_value = getattr(current, curr_field)
        curr_candidates = fetch_struct(
            state=state,
            struct_type=reference.foreign_type,
            field=foreign_field,
            value=curr_value,
            allow_multiple=True,
        )
        curr_candidates = set(curr_candidates)
        if candidates is None:
            candidates = curr_candidates
        else:
            candidates = candidates.intersection(curr_candidates)
            if not candidates:
                raise StructNotFoundError(
                    f"Could not find struct satisfying relations for {reference}"
                )
    if len(candidates) > 1:
        raise DuplicateStructError(
            f"Found multiple structs {candidates} satisfying relations for {reference}"
        )
    assert candidates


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
