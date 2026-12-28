"""
# shared.py

Module registering basic normalization functions for use in a
normalization set.
"""

import re
from typing import Literal

from kayino.constants import (
    BOS_PLACEHOLDER,
    EMPTY_SYMBOL,
    EOS_PLACEHOLDER,
    WORD_EDGE_SYMBOL,
)

"""
## Universal preprocessing

Unicode point replacement and whitepsace normalization happen across
ALL text inputs in Kayino, and are not considered a toggleable normalization
step.
"""

_unicode_token = re.compile(r"U\+([a-f0-9]{4})", flags=re.IGNORECASE)


def _point_to_char(hex_str: re.Match) -> str:
    return chr(int(hex_str.group(1), 16))


def _replace_unicode(text: str):
    """
    For now not a public normalization step, but rather automatically applied
    to all text inputs (so that e.g. a Token can be written with a unicode point.
    """
    return _unicode_token.sub(_point_to_char, text)


def _normalize_whitespace(text: str) -> str:
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def _remove_empty_symbol(text: str) -> str:
    text = text.replace(EMPTY_SYMBOL, "")
    return text


def universal_preproc(text: str) -> str:
    text = _replace_unicode(text)
    text = _remove_empty_symbol(text)
    text = _normalize_whitespace(text)
    return text


def validate_word(text: str) -> str:
    if not text:
        return text

    if text == WORD_EDGE_SYMBOL:
        raise ValueError(
            f"Did not expect text to only be word edge symbol {WORD_EDGE_SYMBOL}"
        )
    if re.search(r"\s", text):
        raise ValueError("function expects a single word with no whitespace")
    stripped_word_edge_symbols = text.strip("#")
    if WORD_EDGE_SYMBOL in stripped_word_edge_symbols:
        raise ValueError(f"Found word edge symbol '#' internal to string {text}")
    if text[0] == WORD_EDGE_SYMBOL:
        text = BOS_PLACEHOLDER + text[1:]

    if text[-1] == WORD_EDGE_SYMBOL:
        text = text[:-1] + EOS_PLACEHOLDER

    return text
