from typing import TypeAliasType, get_args, get_type_hints

from attrs import Factory, fields, frozen
from frozendict import frozendict

from kayino.corpus.models import Corpus
from kayino.phonology.hooks import init_phonology
from kayino.phonology.models import Phonology
from kayino.structs.names import structname
from kayino.structs.query import registry_locations


@frozen
class ProjectState:
    """Project registries and interactive selection, serialized together."""

    phonology: Phonology = Factory(init_phonology)
    corpus: Corpus = Factory(Corpus)
    active_spec: str | None = None


"""
## Name->type mapping for all structs
"""

NAME_TO_STRUCT = {}
TYPE_TO_UNION = {}
STRUCT_TO_REGISTRY = {}
_registry_types = get_type_hints(ProjectState)
for struct_type, (owner, field_name) in registry_locations(ProjectState).items():
    name = structname(struct_type)
    NAME_TO_STRUCT[name] = struct_type
    registry = _registry_types[owner]
    STRUCT_TO_REGISTRY[name] = registry
    collection_type = get_args(get_type_hints(registry)[field_name])[0]
    if collection_type is not struct_type:
        TYPE_TO_UNION[name] = structname(collection_type)

NAME_TO_STRUCT = frozendict(NAME_TO_STRUCT)
TYPE_TO_UNION = frozendict(TYPE_TO_UNION)
MACRO_STRUCT_TYPES = tuple(name for name in NAME_TO_STRUCT if name not in TYPE_TO_UNION)


def resolve_macro_struct_type_name(struct_type_name: str) -> str:
    """
    If `struct_type_name` is the member of a union struct,
    return the macro name for the union. Otherwise, return
    `struct_type_name`.

    This function is useful as the registry stores union
    member structs under the macro struct name.
    """
    struct_type_name = structname(struct_type_name)
    macro_type = TYPE_TO_UNION.get(
        struct_type_name,
        struct_type_name,
    )
    return macro_type


def resolve_struct_type_fields(struct_type_name: str) -> list[str]:
    """Return the sorted attrs field names accepted by the named struct."""
    struct_type = NAME_TO_STRUCT[structname(struct_type_name)]
    if isinstance(struct_type, TypeAliasType):
        struct_type = struct_type.__value__
        subtypes = get_args(struct_type)
        type_fields = set(field.name for member in subtypes for field in fields(member))
        type_fields = sorted(type_fields)
        return type_fields
    return sorted(field.name for field in fields(struct_type))
