"""Canonical names for stored struct types."""

from typing import TypeAliasType


def structname(struct: type | TypeAliasType | str) -> str:
    """Return the lowercase name of a struct class, named alias, or string."""
    return (struct if isinstance(struct, str) else struct.__name__).lower()
