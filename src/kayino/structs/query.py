"""Resolve typed registry collections for reads, writes and validation."""

from functools import cache
from typing import (
    TYPE_CHECKING,
    TypeAliasType,
    get_args,
    get_origin,
    get_type_hints,
)

if TYPE_CHECKING:
    from kayino.project import ProjectState

from attrs import fields

from kayino.models import DuplicateStructError, StructNotFoundError, StructType
from kayino.structs.names import structname


def collection_types(registry: type) -> tuple[tuple[str, StructType], ...]:
    """
    Read the field names and element types of a registry's variadic tuples.
    E.g. for a field `pattern: tuple[Pattern, ...]` return  a tuple
    `("pattern", Pattern)`
    """
    hints = get_type_hints(registry)
    return tuple(
        (name, args[0])
        for name, annotation in hints.items()
        if get_origin(annotation) is tuple
        and len(args := get_args(annotation)) == 2
        and args[1] is Ellipsis
    )


def _is_struct_type(object) -> bool:
    return hasattr(object, "__attrs_attrs__")


def is_union_type(struct_type: StructType) -> bool:
    return isinstance(struct_type, TypeAliasType)


@cache
def registry_locations(
    project: type,
) -> tuple[
    dict[StructType, tuple[str, str]],
    dict[StructType, StructType],
]:
    """
    Index collection aliases and their members by project and registry field.
    E.g. for the `Pattern` object stored under the `Phonology` registry,
    returns {Pattern: ("phonology", "pattern")}
    """
    hints = get_type_hints(project)
    locations = {}
    union_map = {}
    for state_field in fields(project):
        registry = hints[state_field.name]
        if not _is_struct_type(registry):
            continue
        for field_name, stored_type in collection_types(registry):
            members = (
                get_args(stored_type.__value__) if is_union_type(stored_type) else ()
            )
            for target in (stored_type, *members):
                if target in locations:
                    raise ValueError(f"Multiple collections own {target}")
                locations[target] = (state_field.name, field_name)
            for member in members:
                union_map[member] = stored_type
    return locations, union_map


def ownership_map(state: "ProjectState") -> dict[StructType, tuple[str, str]]:
    """Resolve storage addresses from the state class's declared schema."""
    return registry_locations(type(state))[0]


def union_map(state: "ProjectState") -> dict[StructType, StructType]:
    """
    Resolve map of union member -> union type for all struct types in project.
    """
    return registry_locations(type(state))[1]


def is_union_member(
    state: "ProjectState",
    struct_type: StructType,
) -> bool:
    return struct_type in union_map(state)


def get_collection(
    state: "ProjectState",
    struct_type: StructType,
) -> tuple[object, ...]:
    """Read a collection, filtering union members for concrete type queries."""
    owner, field = ownership_map(state)[struct_type]
    values = getattr(getattr(state, owner), field)
    if isinstance(struct_type, type):
        return tuple(value for value in values if isinstance(value, struct_type))
    return values


def fetch_struct(
    state: "ProjectState",
    struct_type: StructType,
    field: str,
    value: object,
) -> object:
    matches = [
        item
        for item in get_collection(
            state,
            struct_type,
        )
        if getattr(
            item,
            field,
        )
        == value
    ]
    if len(matches) > 1:
        raise DuplicateStructError(
            f"Expected only one struct with {field}={value} but got {matches} for {struct_type}"
        )
    if not matches:
        raise StructNotFoundError(f"No struct with {field}={value} for {struct_type}")
    return matches[0]


@cache
def _named_collections(
    registry_type: type,
) -> dict[str, tuple[str, StructType]]:
    """Index the names accepted by readers that only need one registry."""
    from_types = {}
    for field_name, stored_type in collection_types(registry_type):
        from_types[structname(stored_type)] = (field_name, stored_type)
        if isinstance(
            stored_type,
            TypeAliasType,
        ):
            for member in get_args(stored_type.__value__):
                from_types[structname(member)] = (field_name, member)
    return from_types
