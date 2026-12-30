"""Resolve typed registry collections for reads, writes and validation."""

from bisect import bisect_left
from collections import defaultdict
from functools import cache, lru_cache
from operator import itemgetter
from typing import (
    TYPE_CHECKING,
    Any,
    TypeAliasType,
    get_args,
    get_origin,
    get_type_hints,
)

from frozendict import frozendict

if TYPE_CHECKING:
    from kayino.project import ProjectState

from attrs import evolve, frozen

from kayino.models import (
    DuplicateStructError,
    Reference,
    StructMeta,
    StructNotFoundError,
    StructType,
)
from kayino.structs.names import structname


@cache
def struct_dependencies(
    struct_metadata: dict[StructType, StructMeta],
) -> dict[StructType, list[Reference]]:
    """Index the referencing collections by the type they depend on."""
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


def collection_type(
    state: "ProjectState",
    model: StructType,
) -> StructType:
    """Return the named union that stores a member, or the model itself."""
    return state.struct_unions.get(model, model)


def get_collection(
    state: "ProjectState",
    struct_type: StructType,
) -> tuple[object, ...]:
    """Read a collection, filtering union members for concrete type queries."""
    values = getattr(
        state,
        structname(collection_type(state, struct_type)),
    )
    if isinstance(struct_type, type):
        return tuple(value for value in values if isinstance(value, struct_type))
    return values


@frozen(eq=False)
class _CollectionSnapshot:
    """Key the prefix cache by tuple identity without hashing its items."""

    items: tuple[object, ...]

    def __hash__(self) -> int:
        """Hash the identity of the retained tuple."""
        return id(self.items)

    def __eq__(self, other: object) -> bool:
        """Compare immutable collection snapshots by identity."""
        return isinstance(other, _CollectionSnapshot) and self.items is other.items


@lru_cache(maxsize=8)
def _uuid_index(
    snapshot: _CollectionSnapshot,
    struct_type: StructType,
    id_field: str,
) -> tuple[tuple[str, object], ...]:
    """Sort the IDs in the requested view of an immutable collection once."""
    entries = []
    for item in snapshot.items:
        if isinstance(
            struct_type,
            type,
        ) and not isinstance(
            item,
            struct_type,
        ):
            continue
        value = getattr(
            item,
            id_field,
            None,
        )
        if isinstance(value, str):
            entries.append(
                (
                    value if value.islower() else value.lower(),
                    item,
                )
            )
    entries.sort(
        key=itemgetter(0),
    )
    return tuple(entries)


def fetch_uuid_prefix(
    state: "ProjectState",
    struct_type: StructType,
    prefix: str,
    *,
    id_field: str = "_id",
) -> object:
    """Resolve one case-insensitive hex UUID prefix within a collection."""
    prefix = prefix.lower()
    if not 1 <= len(prefix) <= 32 or any(c not in "0123456789abcdef" for c in prefix):
        raise StructNotFoundError(f"Invalid UUID prefix {prefix!r}")
    owner = collection_type(
        state,
        struct_type,
    )
    items = getattr(
        state,
        structname(owner),
    )
    entries = _uuid_index(
        _CollectionSnapshot(items),
        struct_type,
        id_field,
    )
    position = bisect_left(
        entries,
        prefix,
        key=itemgetter(0),
    )
    if position == len(entries) or not entries[position][0].startswith(prefix):
        raise StructNotFoundError(
            f"No {structname(struct_type)} with UUID prefix {prefix!r}"
        )
    if position + 1 < len(entries) and entries[position + 1][0].startswith(prefix):
        raise DuplicateStructError(
            f"UUID prefix {prefix!r} is ambiguous for {structname(struct_type)}"
        )
    return entries[position][1]


@cache
def struct_field_types(model: type) -> dict[str, Any]:
    """Resolve the stored field types without their declaration metadata."""
    return get_type_hints(model)


@cache
def _struct_field_is_dict(
    struct_type: StructType,
    field_name: str,
) -> bool:
    """Identify mapping fields, including across a named union."""
    if isinstance(struct_type, TypeAliasType):
        member_field_is_dict = []
        for member in get_args(struct_type.__value__):
            annotation = struct_field_types(member)[field_name]
            member_field_is_dict.append(get_origin(annotation) is frozendict)
        if any(member_field_is_dict) and not all(member_field_is_dict):
            raise ValueError(
                f"Some union members have dict field and others do not for {field_name=} of {struct_type=}"
            )
        return all(member_field_is_dict)

    return get_origin(struct_field_types(struct_type)[field_name]) is frozendict


def fetch_struct(
    state: "ProjectState",
    struct_type: StructType,
    field: str | None = None,
    value: object | None = None,
    field_map: dict | None = None,
    allow_multiple: bool = False,
    subset_match: bool = False,
) -> StructType | tuple[StructType, ...]:
    """Find structs by field values or by the keys of a mapping field."""
    if field_map is None:
        if field is None:
            raise ValueError("`field` must not be None if `field_map` is None")
        field_map = {field: value}
    elif field is not None or value is not None:
        raise ValueError("`field` and `value` must be None when passing `field_map`.")

    matches = get_collection(state, struct_type)
    for field_key, field_value in field_map.items():
        if (
            _struct_field_is_dict(
                struct_type=struct_type,
                field_name=field_key,
            )
            and type(field_value) is tuple
        ):
            # Special case: sometimes a struct may be selected for a mapping field
            # by querying the keys for the mapping, not the entire mapping
            value_set = set(field_value)
            if len(value_set) != len(field_value):
                raise ValueError(
                    f"No duplicate items allowed when querying a mapping by its keys, but got {value}"
                )
            if subset_match:
                matches = [
                    m for m in matches if value_set in set(getattr(m, field_key).keys())
                ]
            else:
                matches = [
                    m for m in matches if set(getattr(m, field_key).keys()) == value_set
                ]
        elif subset_match:
            if isinstance(field_value, frozendict):
                field_value = set(field_value.keys())
            elif isinstance(field_value, tuple):
                field_value = set(field_value)
            else:
                field_value = {field_value}

            candidate_values = [getattr(m, field_key) for m in matches]
            if isinstance(candidate_values[0], frozendict):
                candidate_values = [set(val.keys()) for val in candidate_values]
            else:
                candidate_values = [set(val) for val in candidate_values]
            match_indices = [
                i for i, val in enumerate(candidate_values) if field_value in val
            ]
            matches = [matches[i] for i in match_indices]
        else:
            matches = [m for m in matches if getattr(m, field_key) == field_value]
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
