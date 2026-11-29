"""Resolve typed registry collections for reads, writes and validation."""

from functools import cache
from typing import (
    TYPE_CHECKING,
    Any,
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
    """Read the field names and element types of a registry's variadic tuples."""
    hints = get_type_hints(registry)
    return tuple(
        (name, args[0])
        for name, annotation in hints.items()
        if get_origin(annotation) is tuple
        and len(args := get_args(annotation)) == 2
        and args[1] is Ellipsis
    )


@cache
def registry_locations(project: type) -> dict[StructType, tuple[str, str]]:
    """Index collection aliases and their members by project and registry field."""
    hints = get_type_hints(project)
    locations = {}
    for state_field in fields(project):
        registry = hints[state_field.name]
        if not hasattr(
            registry,
            "__attrs_attrs__",
        ):
            continue
        for field_name, stored_type in collection_types(registry):
            members = (
                get_args(stored_type.__value__)
                if isinstance(
                    stored_type,
                    TypeAliasType,
                )
                else ()
            )
            for target in (stored_type, *members):
                if target in locations:
                    raise ValueError(f"Multiple collections own {target}")
                locations[target] = (state_field.name, field_name)
    return locations


def ownership_map(state: "ProjectState") -> dict[StructType, tuple[str, str]]:
    """Resolve storage addresses from the state class's declared schema."""
    return registry_locations(type(state))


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


def get_structs(
    struct_type_name: str,
    registry: object,
) -> tuple[Any, ...]:
    """Read the named collection from a domain registry, filtering union members."""
    field_name, target = _named_collections(type(registry))[
        structname(struct_type_name)
    ]
    items = getattr(
        registry,
        field_name,
    )
    if isinstance(
        target,
        type,
    ):
        return tuple(
            item
            for item in items
            if isinstance(
                item,
                target,
            )
        )
    return items


def fetch_struct(
    struct_type_name: str,
    field: str,
    value: object,
    registry: object,
) -> Any:
    """Return a unique match in a domain registry or raise a lookup error."""
    matches = [
        item
        for item in get_structs(
            struct_type_name,
            registry,
        )
        if getattr(
            item,
            field,
        )
        == value
    ]
    if len(matches) > 1:
        raise DuplicateStructError(
            f"Expected only one struct with {field}={value} but got {matches}"
        )
    if not matches:
        raise StructNotFoundError(f"No struct with {field}={value}")
    return matches[0]
