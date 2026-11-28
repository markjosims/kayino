"""Resolve typed registry collections for reads, writes and validation."""

from typing import TYPE_CHECKING, TypeAliasType, TypeVar, get_args, get_type_hints

if TYPE_CHECKING:
    from kayino.project import ProjectState

RegistryT = TypeVar("RegistryT")
StructType = type | TypeAliasType

from attrs import fields


def ownership_map(state: "ProjectState") -> dict[StructType, tuple[str, str]]:
    """Map each collection type and union member to its project and registry fields.

    A union collection owns its members even if a legacy registry also has a
    separate field for one member. Conflicting owners raise ValueError.
    """
    owners = {}
    for state_field in fields(type(state)):
        registry = getattr(state, state_field.name)
        if not hasattr(type(registry), "__attrs_attrs__"):
            continue
        hints = get_type_hints(type(registry))
        collections = []
        for field in fields(type(registry)):
            annotation = hints[field.name]
            args = get_args(annotation)
            if not args or not isinstance(getattr(registry, field.name), tuple):
                continue
            item_type = args[0]
            members = (
                get_args(item_type.__value__)
                if isinstance(item_type, TypeAliasType)
                else ()
            )
            collections.append((field.name, item_type, members))
        union_members = {member for _, _, members in collections for member in members}
        for name, item_type, members in collections:
            if not members and item_type in union_members:
                continue  # historical duplicate storage field; union owns the members
            for target in (item_type, *members):
                if target in owners:
                    raise ValueError(f"Multiple registries own {target}")
                owners[target] = (state_field.name, name)
    return owners


def get_collection(
    state: "ProjectState", struct_type: StructType, *, registry_name: str | None = None
) -> tuple[object, ...]:
    """Read a collection; concrete type queries filter union members by type.

    A registry name, when supplied, must match the resolved owner.
    """
    owner, field = ownership_map(state)[struct_type]
    if registry_name is not None and owner != registry_name:
        raise ValueError(f"{struct_type} is not in {registry_name}")
    values = getattr(getattr(state, owner), field)
    if isinstance(struct_type, type):
        return tuple(value for value in values if isinstance(value, struct_type))
    return values


def register_collection(registry: RegistryT, key: str, item: object) -> RegistryT:
    """Return a registry with an item added to one ordered collection."""
    from attrs import evolve

    return evolve(registry, **{key: getattr(registry, key) + (item,)})
