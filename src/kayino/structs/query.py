"""Resolve typed registry collections for reads, writes and validation."""

from collections import defaultdict
from functools import cache
from typing import (
    TYPE_CHECKING,
    Literal,
    TypeAliasType,
    get_args,
    get_origin,
    get_type_hints,
)

from frozendict import frozendict

if TYPE_CHECKING:
    from kayino.project import ProjectState

from attrs import evolve, fields, fields_dict

from kayino.models import (
    DuplicateStructError,
    Reference,
    StructMeta,
    StructNotFoundError,
    StructType,
)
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


@cache
def struct_dependencies(
    struct_metadata: dict[StructType, StructMeta],
) -> dict[StructType, list[Reference]]:
    """
    Index collection aliases and their members by project and registry field.
    E.g. for the `Pattern` object stored under the `Phonology` registry,
    returns {Pattern: ("phonology", "pattern")}
    """
    struct_to_dependencies = defaultdict(list)
    for source_struct, struct_meta in struct_metadata.items():
        for item_check in struct_meta.item_checks:
            if isinstance(item_check, Reference):
                dependency_reference = evolve(
                    item_check,
                    foreign_type=source_struct,
                )
                struct_to_dependencies[item_check.foreign_type].append(
                    dependency_reference
                )
    return struct_to_dependencies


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


@cache
def _struct_field_is_dict(
    struct_type: StructType,
    field_name: str,
):
    if isinstance(struct_type, TypeAliasType):
        member_field_is_dict = []
        for member in get_args(struct_type):
            attribute = fields_dict(member)[field_name]
            member_field_is_dict.append(get_origin(attribute.type) is frozendict)
        if any(member_field_is_dict) and not all(member_field_is_dict):
            raise ValueError(
                f"Some union members have dict field and others do not for {field_name=} of {struct_type=}"
            )
        return all(member_field_is_dict)

    attribute = fields_dict(struct_type)[field_name]
    return get_origin(attribute.type) is frozendict


def fetch_struct(
    state: "ProjectState",
    struct_type: StructType,
    field: str | None = None,
    value: object | None = None,
    field_map: dict | None = None,
    allow_multiple: bool = False,
) -> StructType | tuple[StructType, ...]:
    if field_map is None:
        if field is None:
            raise ValueError("`field` must not be None if `field_map` is None")
        field_map = {field: value}
    elif field is not None or value is not None:
        raise ValueError("`field` and `value` must be None when passing `field_map`.")

    matches = get_collection(state, struct_type)
    for key, value in field_map.items():
        if (
            _struct_field_is_dict(
                struct_type=struct_type,
                field_name=key,
            )
            and type(value) is tuple
        ):
            # Special case: sometimes a struct may be selected for a mapping field
            # by querying the keys for the mapping, not the entire mapping
            value_set = set(value)
            if len(value_set) != len(value):
                raise ValueError(
                    f"No duplicate items allowed when querying a mapping by its keys, but got {value}"
                )
            matches = [m for m in matches if set(getattr(m, key).keys()) == value_set]
        else:
            matches = [m for m in matches if getattr(m, key) == value]
        if not matches:
            break

    if len(matches) > 1 and not allow_multiple:
        raise DuplicateStructError(
            f"Expected only one struct with {field_map} but got {matches} for {structname(struct_type)}"
        )
    elif allow_multiple:
        return matches

    if not matches:
        raise StructNotFoundError(f"No struct with {field_map} for {struct_type}")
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
