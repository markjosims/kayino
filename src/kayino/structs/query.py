"""Resolve typed registry collections for reads, writes and validation."""

from functools import cache
from typing import (
    TYPE_CHECKING,
    TypeAliasType,
    TypeVar,
    get_args,
    get_origin,
    get_type_hints,
)

if TYPE_CHECKING:
    from kayino.project import ProjectState

RegistryT = TypeVar("RegistryT")
StructType = type | TypeAliasType

from attrs import evolve, fields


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


def register_collection(
    registry: RegistryT,
    key: str,
    item: object,
) -> RegistryT:
    """Return a registry with an item added to one ordered collection."""
    return evolve(registry, **{key: getattr(registry, key) + (item,)})
