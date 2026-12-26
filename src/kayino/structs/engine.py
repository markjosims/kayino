"""Immutable project struct operations shared by Python and the REPL."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Literal, get_origin

from attrs import evolve, fields
from cattrs import ClassValidationError, structure
from frozendict import frozendict
from prompt_toolkit.formatted_text import FormattedText

from kayino.models import KayinoError, StructNotFoundError, StructRenameError
from kayino.structs.names import structname
from kayino.structs.query import ownership_map, union_map

if TYPE_CHECKING:
    from kayino.project import ProjectState

type MutationType = Literal[
    "update",
    "append",
    "pop",
]


def _commit(
    state: ProjectState,
    model: type,
    items: tuple[object, ...],
) -> ProjectState:
    """Build and validate a candidate for the collection that owns model."""
    owner, key = ownership_map(state)[model]
    registry = evolve(
        getattr(
            state,
            owner,
        ),
        **{key: items},
    )
    candidate = evolve(
        state,
        **{owner: registry},
    )
    for target, meta in state.struct_metadata.items():
        if meta.collection_checks and ownership_map(state)[target] == (owner, key):
            for check in meta.collection_checks:
                check(candidate)
    return candidate


def _position(
    items: tuple[object, ...],
    item: object,
) -> int:
    """Prefer the selected instance so duplicate-valued texts remain distinct."""
    for index, current in enumerate(items):
        if current is item:
            return index
    try:
        return items.index(item)
    except ValueError as error:
        raise StructNotFoundError(f"Struct is not in the project: {item}") from error


def _collection(
    state: ProjectState,
    model: type,
) -> tuple[object, ...]:
    """Read the whole owning tuple, including other members of a union."""
    owner, key = ownership_map(state)[model]
    return getattr(
        getattr(
            state,
            owner,
        ),
        key,
    )


def add[T](
    struct_type: type[T],
    fields: Mapping[str, Any],
    state: ProjectState,
) -> tuple[T, ProjectState]:
    """Construct, validate and append a concrete struct to its owning collection."""
    if not isinstance(
        struct_type,
        type,
    ):
        raise TypeError(f"Cannot add union type {structname(struct_type)}")
    if struct_type not in state.struct_metadata:
        raise ValueError(f"No add registration for {structname(struct_type)}")
    meta = state.struct_metadata[struct_type]
    union_model = union_map(state).get(struct_type, None)
    union_meta = state.struct_metadata[union_model] if union_model else None

    data = dict(fields)
    try:
        item = structure(
            data,
            struct_type,
        )
    except ClassValidationError as e:
        raise KayinoError(e) from e

    item_checks = meta.item_checks
    if union_meta is not None:
        item_checks = item_checks + union_meta.item_checks

    for check in item_checks:
        check(
            item,
            state,
        )
    items = _collection(
        state,
        struct_type,
    )
    return item, _commit(
        state,
        struct_type,
        (*items, item),
    )


def update[T](
    item: T,
    changes: Mapping[str, Any],
    state: ProjectState,
    *,
    mutation_type: MutationType = "update",
) -> tuple[T, ProjectState]:
    """
    Apply field mutations, validate, and replace the selected item.
    "update" mutations simply replace the field with the incoming value,
    whereas "append" and "pop" mutations require a transform hook to be
    specified in the StructMeta.
    """
    model = type(item)
    meta = state.struct_metadata[model]
    union_model = union_map(state).get(model, None)
    union_meta = state.struct_metadata[union_model] if union_model else None
    items = _collection(
        state,
        model,
    )
    position = _position(
        items,
        item,
    )
    field_types = {field.name: field.type for field in fields(model)}
    values = {}
    for field, incoming_value in changes.items():
        field_type = get_origin(field_types[field])
        if field in ("id", "name"):
            raise StructRenameError("Renaming structs not supported.")
        if field not in field_types:
            raise KayinoError(f"Unknown field: {field}")

        if mutation_type == "update":
            values[field] = structure(
                incoming_value,
                field_types[field],
            )
        elif mutation_type == "append":
            if field_type is frozendict:
                key, mapping_value = incoming_value
                orig = getattr(item, field)
                values[field] = orig | {key: mapping_value}
            elif field_type is tuple:
                orig = getattr(item, field)
                values[field] = orig + (incoming_value,)
            else:
                raise ValueError(f"Cannot mutate {field_type}")
        elif mutation_type == "pop":
            if field_type is frozendict:
                orig = getattr(item, field)
                values[field] = {k: v for k, v in orig.items() if k != incoming_value}
            elif field_type is tuple:
                orig = getattr(item, field)
                values[field] = tuple(
                    value for value in orig if value != incoming_value
                )
            else:
                raise ValueError(f"Cannot mutate {field_types[field]}")
        else:
            raise ValueError(f"Unknown mutation type {mutation_type}")

    updated = evolve(
        item,
        **values,
    )
    candidate = _commit(
        state,
        model,
        (*items[:position], *items[position + 1 :], updated),
    )
    item_checks = meta.item_checks
    if union_meta is not None:
        item_checks = item_checks + union_meta.item_checks
    for check in item_checks:
        check(
            updated,
            candidate,
        )
    return updated, candidate


def remove[T](
    item: T,
    state: ProjectState,
) -> tuple[T, ProjectState]:
    """Check dependencies and remove only the selected struct."""
    model = type(item)
    meta = state.struct_metadata[model]
    union_model = union_map(state).get(model, None)
    union_meta = state.struct_metadata[union_model] if union_model else None
    items = _collection(
        state,
        model,
    )
    position = _position(
        items,
        item,
    )
    removal_checks = meta.removal_checks
    if union_meta is not None:
        removal_checks = removal_checks + union_meta.removal_checks
    for check in removal_checks:
        check(
            item,
            state,
        )
    return item, _commit(
        state,
        model,
        items[:position] + items[position + 1 :],
    )
