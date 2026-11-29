from __future__ import annotations

from collections.abc import Callable

from attrs import Factory, frozen


@frozen
class StructMeta:
    model: object
    pattern: str
    success: Callable
    aliases: tuple[str, ...] = Factory(tuple)
    item_checks: tuple[Callable, ...] = Factory(tuple)


"""
## Special error classes
"""


class KayinoError(Exception):
    pass


class DuplicateStructError(KayinoError):
    pass


class StructNotFoundError(KayinoError):
    pass


class MalformedStructArrayError(KayinoError):
    pass


class FsaCompilationError(KayinoError):
    pass


class StructDependencyError(KayinoError):
    pass


class StructRenameError(KayinoError):
    pass


class MappingConflictError(KayinoError):
    pass


class StateSaveError(KayinoError):
    pass


class StateLoadError(KayinoError):
    pass
