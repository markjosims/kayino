from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Literal, TypeAliasType

from frozendict import frozendict

if TYPE_CHECKING:
    from prompt_toolkit.formatted_text import FormattedText

    from kayino.project import ProjectState

from attrs import Factory, field, frozen

type StructType = type | TypeAliasType
type CommandKey = tuple[str, ...]
type ItemCheck = Callable[[Any, ProjectState], None]
type ItemTransform = Callable[[Any, ProjectState], tuple[Any, ProjectState]]
type CollectionCheck = Callable[[ProjectState], None]
type Transform = Callable[[Any, Any], Any]
type Response = str | FormattedText
type CommandHandler = Callable[[dict, ProjectState], tuple[Response, ProjectState]]
type Success = Callable[[Any], Response]


@frozen
class CommandMeta:
    """Declare syntax and optional hooks for a single command.

    Common add, remove, and list entries supply an argument fragment. Other
    commands supply a complete expression with verb and optional subverb.

    A mutation adapter resolves REPL selectors and returns the selected item
    and field changes. The engine applies and validates those changes.

    Attributes:
        pattern: Regex string describing captures for parsing current command.
        convert: Mapping of capture names to functions that prepare the captured
            value before passing to `cattrs.structure`, e.g. converting "1" to
            an integer type, or parsing a mapping "a > b; c > d" to a dictionary.
        resolve: Function that takes parsed kwargs and project state and applies
            any transformations to the kwargs needed before calling `cattrs.structure`,
            e.g. resolving a positional index referencing another struct to a
            stable UUID for that struct.
        success: A function that takes an add/remove/update result and returns a formatted
            string to be rendered on successful command completion.
        handler: An optional function that handles all state mutation and result
            message creation. Used for all commands that are not add/remove/update/list
            operations.
        mutation: Function taking parsed kwargs and the current project state and
            returning the current struct and a dictionary of incoming values for
            the current update operation.
        pattern_includes_separator: Whether the argument fragment includes its
            own whitespace separator after the struct name.
    """

    pattern: str = ""
    convert: Callable[[dict], dict] | None = None
    resolve: Callable[[dict, ProjectState], dict] | None = None
    success: Success | None = None
    handler: CommandHandler | None = None
    mutation: Callable[[dict, ProjectState], tuple[Any, dict]] | None = None
    pattern_includes_separator: bool = False


@frozen
class StructMeta:
    """
    A struct or named union's command surface and backend lifecycle hooks.

    Attributes:
        model: the type of struct the current meta scopes to
        aliases: all strings the user may refer to the struct by
        commands: metadata for add/remove/list/mutate commands scoped
            to the current struct
        item_checks: [Optional] References or validation hooks checked after kwargs->struct
            build step and before committing to registry for `add` and `update`
            operations. Receives current struct and project state as args.
            Raises an error if the data for a struct is invalid, e.g. a
            pattern string cannot be compiled to an FSA. NB: these should
            only be used for validation logic that requires access to the
            Kayino project state, any validation which can be done using
            only the struct data or kwargs should be implemented as a native
            `attrs` validator in the model definition for the given struct.
        item_transforms: [Optional] Transform hook called after kwargs->struct
            build step and before committing to registry for `add` and `update`
            operations. Receives current struct and project state as args and
            returns mutated struct and project state.
            E.g. adding tokens for each [feature=value] tag for a given Feature
            object upon commit.
        collection_checks: [Optional] Validation hook called before finalizing
            registry commit for add, update and remove operations. Receives project
            state as the single arg. E.g. validation logic tests if committing
            the struct would invalidate the global state.
        removal_checks: [Optional] Validation hooks called before removing a struct.
            Receives the current struct and project state as args. Raises an error
            if the struct cannot be removed e.g. because another struct depends on it.
        removal_transforms: [Optional] Transform hook called before removing a struct.
            E.g. removing tokens for each [feature=value] tag for a given Feature object
            pending deletion.
        list_columns: [Optional] map of column name to rendering function,
            enables rendering columns other than the struct field data.
        apply_hook: [Optional] function that handles "apply" logic for the given struct
            (e.g. applying a rewrite function or feature marker to some input string)
            inputting command kwargs and returning a formatted text with the application
            output.
    """

    model: StructType
    aliases: tuple[str, ...] = ()
    commands: frozendict[CommandKey, CommandMeta] = field(
        factory=frozendict,
        converter=frozendict,
    )
    item_checks: tuple[ItemCheck | Reference, ...] = ()
    item_transforms: tuple[ItemTransform, ...] = ()
    # TODO: not supported by engine yet!
    # TODO: add symbol builders to FeatureValue struct!
    collection_checks: tuple[CollectionCheck, ...] = ()
    removal_checks: tuple[ItemCheck, ...] = ()
    removal_transforms: tuple[ItemTransform, ...] = ()
    list_columns: frozendict[str, Callable[[Any], str]] = field(
        factory=frozendict,
        converter=frozendict,
    )
    apply_hook: Callable[[dict, ProjectState], FormattedText] | None = None


"""
## Special error classes
"""


class KayinoError(Exception):
    pass


class DuplicateStructError(KayinoError):
    pass


class StructNotFoundError(KayinoError):
    pass


class FstCompilationError(KayinoError):
    pass


class StructDependencyError(KayinoError):
    pass


class StructRenameError(KayinoError):
    pass


class MappingConflictError(KayinoError):
    pass


class FeatvecConfictError(KayinoError):
    pass


class CorpusReadError(KayinoError):
    pass


class StateSaveError(KayinoError):
    pass


class StateLoadError(KayinoError):
    pass


class MalformedAudioError(KayinoError):
    pass


"""
### References and relations

## FieldRelation type
triple containing current field name, foreign field name, relation type "single", "array"
or "map"

- "single" indicates that the current field contains a single value which must equal the
    value of the foreign field on the referenced struct
- "array" indicates that the current field contains an array of values each of which
    must equal the value of the foreign field on a referenced struct
- "map" indicates that the current field contains a key, value mapping where the keys
    and values must equal the value of some foreign field on a referenced struct, where
    the foreign field name is a 2-ple indicating the field that matches the mapping keys
    and the field that matches the mapping values.

"""
type FieldRelation = (
    tuple[
        str,
        str,
        Literal["single", "array", "subset"],
    ]
    | tuple[str, tuple[str, dict[str, str]], Literal["array"]]
    | tuple[str, tuple[str, str], Literal["map"]]
)


@frozen
class Reference:
    foreign_type: StructType
    relations: tuple[FieldRelation, ...]
