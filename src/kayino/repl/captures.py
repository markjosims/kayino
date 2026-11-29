"""Capture fragments and conversions shared by command declarations."""

from collections.abc import Callable
from typing import Any

_word_or_quoted = r'("[^"]+"|[^\s]+)'
_index = r"(?P<index>\d+)"
_name_word = r"(?P<name>\w+)"
_pattern_string = r"(?P<pattern><\w+>)"
_string_pattern_word = r"(?P<string><\w+>)"
_string = rf"(?P<string>{_word_or_quoted})"
_value_string = rf"(?P<value>{_word_or_quoted})"
_target_string = rf"(?P<target>{_word_or_quoted})"
_text = r"(?P<text>.*)"
_string_text = r"(?P<string>.*)"
_text_quoted = r'"(?P<text>[^"]*)"'
_description_quoted = r'"(?P<description>[^"]*)"'


def _parse_text(text: str) -> str:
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
