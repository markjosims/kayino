"""Capture fragments and conversions shared by command declarations."""

from collections.abc import Callable
from typing import Any

word_or_quoted = r'("[^"]+"|[^\s]+)'
index = r"(?P<{argname}>\d+)"
floatnum = r"(?P<{argname}>\d+(\.\d+)?)"
word = r"(?P<{argname}>\w+)"
wordlist = r"(?P<{argname}>[\w\s]+)"
string = rf"(?P<{{argname}}>{word_or_quoted})"
pattern_string = r"(?P<{argname}><\w+>)"
text = r"(?P<{argname}>.*)"
quoted = r'"(?P<{argname}>[^"]*)"'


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
