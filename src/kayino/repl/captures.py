"""Capture fragments and conversions shared by command declarations."""

from collections.abc import Callable
from typing import Any

"""
### Captures

Reusable regex captures for various argument types.
"""
word_or_quoted_cap = r'("[^"]+"|[^\s]+)'
featval_cap = r"(\w+)=(\w+)"

index_cap = r"(?P<{argname}>\d+)"
floatnum_cap = r"(?P<{argname}>\d+(\.\d+)?)"
word_cap = r"(?P<{argname}>\w+)"
wordlist_cap = r"(?P<{argname}>\w[\w\s]*)"
string_cap = rf"(?P<{{argname}}>{word_or_quoted_cap})"
pattern_string_cap = r"(?P<{argname}><\w+>)"
text_cap = r"(?P<{argname}>.*)"
quoted_cap = r'"(?P<{argname}>[^"]*)"'
featvec_cap = r"<:(?P<{argname}>(\w+=\w+,\s*)*(\w+=\w+),?\s*):>"
featnames_cap = r"<:(?P<{argname}>(\w+,\s*)*(\w+),?\s*):>"

"""
### Arguments

Reusable pre-populated captures or groups of captures.
"""

word_or_index_arg = (
    rf"({word_cap.format(argname='name')}|{index_cap.format(argname='index')})"
)
featval_arg = (
    word_cap.format(argname="feature_name")
    + "="
    + word_cap.format(argname="feature_value")
)


def parse_text(text: str) -> str:
    """Decode quoted text and the command syntax for an empty string."""
    value = text.strip('"').removesuffix(";")
    return "" if value == "<Empty>" else value


def convert_captures(
    captures: dict[str, Any],
    converters: dict[str, Callable[[str], Any]],
    renames: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Apply the command's converters and optional capture renames."""
    names = renames or {}
    return {
        names.get(
            name,
            name,
        ): converters[name](value) if name in converters else value
        for name, value in captures.items()
    }
