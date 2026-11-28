"""Shared struct operations and compatibility exports for the legacy app."""

def __getattr__(name):
    from importlib import import_module
    legacy = import_module("kayino.structs.legacy")
    try:
        return getattr(legacy, name)
    except AttributeError:
        raise AttributeError(name) from None
