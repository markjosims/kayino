from __future__ import annotations

from types import NoneType
from typing import TYPE_CHECKING, Any, Callable, get_args

from kayino.models import (
    DuplicateStructError,
    Reference,
    StructNotFoundError,
    StructType,
)
from kayino.structs.query import (
    fetch_struct,
    fetch_uuid_prefix,
    get_collection,
    struct_field_types,
)

if TYPE_CHECKING:
    from kayino.project import ProjectState


def is_unset_reference(
    source: object,
    field: str,
    value: object,
) -> bool:
    """Treat null as an absent scalar reference on a nullable source field."""
    return value is None and NoneType in get_args(
        struct_field_types(type(source))[field]
    )


def validate_references(
    current: object,
    state: ProjectState,
    reference: Reference,
) -> None:
    """
    Require every referenced struct to exist in the project state.
    The `Reference` object specifies the referenced struct type and
    the relationship between the referenced struct's field data and
    that of the current. The latter is conveyed via the `FieldRelation`
    object under `reference.relations`, which is a triple of shape
    (curr_field, foreign_field, relation_type).

    If `reference` has a single `FieldRelation`, then it may be one of
    `array`, `single` or `map`, interpreted as follows:

    - single: `curr_field` contains a single value that matches the
        value of `foreign_field` for the referenced struct. The default
        usage is to point at a unique identifier like `name`
        or `_id` for the foreign struct.
    - array: `curr_field` contains an array of values, each of which
        matches some foreign struct whose value at `foreign_field`
        matches the given array element. The default usage is an array
        containing unique identifiers like `name` or `_id` for foreign
        structs.
    - map: `curr_field` contains a key, value mapping and `foreign_field`
        is a couple of strs (key_field, value_field) where each key, value
        pair in the mapping references some struct whose `key_field` and
        `value_field` data match the key, value pair in `current`.
        E.g. a `feature_values` mapping field is validated against
        `FeatureValue` structs: every key must match `FeatureValue.feature`
        and every value must match `FeatureValue.name`.

    If `reference.relations` has multiple `FieldRelation` objects, then
    they must be either `single` or `subset`, interpreted as follows:

    - single: As above, points to a struct whose `foreign_field` contains
        the same data as `current.curr_field`. When multiple `FieldRelation`
        objects are passed, the referenced struct must match ALL `curr_field`
        -> `foreign_field` relations in the array. E.g. `FeatureMarker` must
        match `FeatureMarker.feature_name` -> `FeatureValue.feature` and
        `FeatureMarker.feature_value` -> `FeatureValue.name`.
    - subset: `curr_field` points to a value, array or map of values that must
        be a subset of the array or mapping at `foreign_field` for the
        referenced struct.

        If `curr_field` is a map, then only the keys are used for validating
        the subset relation, likewise if `foreign_field` is a map, only validate
        against the mapping keys. In other words, this relation type does NOT
        handle key->value map validation.

        This relation type is only allowed when multiple `FieldRelation`
        objects are passed, and only when at least one `FieldRelation` has

    """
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
            if is_unset_reference(
                current,
                curr_field,
                curr_value,
            ):
                return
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
        elif relation_type == "subset":
            raise ValueError(
                "`subset` relation type only allowed when multiple `FieldRelations` are passed."
            )
        else:
            raise ValueError(f"Unknown {relation_type=}")
        return

    if not all(
        relation_type in ("single", "subset")
        for _, _, relation_type in reference.relations
    ):
        raise ValueError(
            "Only `single` and `subset` relation types are allowed if field relations are passed."
        )
    if not any(
        relation_type == "single" for _, _, relation_type in reference.relations
    ):
        raise ValueError(
            "At least one relation must be of type `single` when multiple field relations are passed."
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
            subset_match=True,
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
    """Read a stable ID from the record at a zero-based collection index."""
    foreign_structs = get_collection(
        state,
        foreign_type,
    )
    if not 0 <= index < len(foreign_structs):
        raise StructNotFoundError(
            f"Index {index} out of range: only {len(foreign_structs)} {foreign_type} present"
        )
    foreign = foreign_structs[index]
    id_value = getattr(
        foreign,
        id_field,
    )
    if not isinstance(id_value, (int, str)):
        raise ValueError(
            f"Id field must be str or int, got {type(id_value)} {id_value=}"
        )
    return id_value


def resolve_reference_index(
    reference: Reference,
    *,
    capture: str = "index",
) -> Callable[[dict[str, Any], ProjectState], dict[str, Any]]:
    """Bind a REPL index or UUID prefix to a scalar reference's stored value."""
    if len(reference.relations) != 1:
        raise ValueError("Index resolution requires one scalar relation")
    source_field, target_field, relation_type = reference.relations[0]
    if relation_type != "single":
        raise ValueError("Index resolution requires one scalar relation")

    def resolve(
        captures: dict[str, Any],
        state: ProjectState,
    ) -> dict[str, Any]:
        """Replace the selector with the referenced record's stable ID."""
        index = captures.pop(
            capture,
            None,
        )
        prefix = captures.pop(
            "uuid_prefix",
            None,
        )
        if prefix is not None:
            foreign = fetch_uuid_prefix(
                state,
                reference.foreign_type,
                prefix,
                id_field=target_field,
            )
            captures[source_field] = getattr(
                foreign,
                target_field,
            )
        elif index is not None:
            captures[source_field] = index_to_id(
                state,
                index=index,
                foreign_type=reference.foreign_type,
                id_field=target_field,
            )
        return captures

    return resolve
