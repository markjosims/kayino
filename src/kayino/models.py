from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, TypeAliasType

if TYPE_CHECKING:
    from prompt_toolkit.formatted_text import FormattedText

    from kayino.project import ProjectState

from attrs import Factory, frozen

type StructType = type | TypeAliasType
type CommandKey = tuple[str, ...]
type Arguments = dict[str, Any]
type ItemCheck = Callable[[Any, ProjectState], None]
type CollectionCheck = Callable[[ProjectState], None]
type Transform = Callable[[Any, Any], Any]
type Response = str | FormattedText
type CommandHandler = Callable[[Arguments, ProjectState], tuple[Response, ProjectState]]
type Success = Callable[[Any], Response]


@frozen
class CommandMeta:
    """Declare syntax and optional hooks for a single command.

    Common add, remove, and list entries supply an argument fragment. Other
    commands supply a complete expression with verb and optional subverb.

    A mutation adapter resolves REPL selectors and returns the selected item
    and field changes. The engine applies and validates those changes.
    """

    pattern: str = ""
    convert: Callable[[Arguments], Arguments] | None = None
    resolve: Callable[[Arguments, ProjectState], Arguments] | None = None
    success: Success | None = None
    handler: CommandHandler | None = None
    mutation: Callable[[Arguments, ProjectState], tuple[Any, Arguments]] | None = None


@frozen
class StructMeta:
    """A struct or named union's command surface and backend lifecycle hooks."""

    model: StructType
    aliases: tuple[str, ...] = ()
    commands: Mapping[CommandKey, CommandMeta] = Factory(dict)
    item_checks: tuple[ItemCheck, ...] = ()
    collection_checks: tuple[CollectionCheck, ...] = ()
    removal_checks: tuple[ItemCheck, ...] = ()
    prepare: Callable[[Arguments], Arguments] | None = None
    list_columns: Mapping[str, Callable[[Any], str]] = Factory(dict)
    mutations: Mapping[tuple[str, str], Transform] = Factory(dict)


"""
## Special error classes
"""


class KayinoError(Exception):
    pass


class DuplicateStructError(KayinoError):
    pass


class StructNotFoundError(KayinoError):
    pass


class FsaCompilationError(KayinoError):
    pass


class StructDependencyError(KayinoError):
    pass


class StructRenameError(KayinoError):
    pass


class MappingConflictError(KayinoError):
    pass


class CorpusReadError(KayinoError):
    pass


class StateSaveError(KayinoError):
    pass


class StateLoadError(KayinoError):
    pass


class MalformedAudioError(KayinoError):
    pass
