"""Common project struct insertion, independent of the REPL."""

from typing import TYPE_CHECKING, Any, TypeAliasType, TypeVar

if TYPE_CHECKING:
    from kayino.project import ProjectState

T = TypeVar("T")

from attrs import evolve
from cattrs import structure

from kayino.structs.query import ownership_map, register_collection


def add(
    struct_type: type[T], fields: dict[str, Any], state: "ProjectState"
) -> tuple[T, "ProjectState"]:
    """Construct and register a concrete struct without changing the input state.

    Run the registered item checks before insertion and collection checks on
    the candidate project. Validation errors propagate and the candidate is
    returned only if every check succeeds. Union aliases cannot be constructed.
    """
    if isinstance(struct_type, TypeAliasType):
        raise ValueError(f"Cannot add union type {struct_type.__name__}")
    # Domain registrations depend on shared hooks; defer composition until use.
    from kayino.registrations import registry_checks, structs

    registration = next(
        (entry for entry in structs if entry.model is struct_type), None
    )
    if registration is None:
        raise ValueError(f"No add registration for {struct_type}")
    item = structure(fields, struct_type)
    for check in registration.item_checks:
        check(item, state)
    owner, key = ownership_map(state)[struct_type]
    registry = getattr(state, owner)
    registry = register_collection(registry, key, item)
    candidate = evolve(state, **{owner: registry})
    for macro, checks in registry_checks.items():
        if ownership_map(candidate)[macro] == (owner, key):
            for check in checks:
                check(candidate)
    return item, candidate
