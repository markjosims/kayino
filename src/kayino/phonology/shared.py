"""
# shared.py

Module registering basic normalization functions for use in a
normalization set.
"""

import re

from kayino.constants import EMPTY_SYMBOL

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


def enforce_single_word(text: str):
    if re.search(r"\s", text):
        raise ValueError("function expects a single word with no whitespace")
