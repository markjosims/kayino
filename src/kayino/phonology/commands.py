"""Tokenization command syntax; processing uses the existing REPL renderer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from prompt_toolkit.formatted_text import FormattedText

from kayino.models import KayinoError
from kayino.phonology.acceptor import tokenize_str
from kayino.phonology.models import Pattern, Phonology, Token
from kayino.repl.argwords import TEXT
from kayino.repl.styles import TOKEN_STYLES

if TYPE_CHECKING:
    from kayino.project import ProjectState

TOKENIZE_PATTERN = (
    r"((?P<verb>tokenize|tkz) \s+ "
    r'((?P<index>\d+)|"(?P<text>[^"]*)"|' + TEXT.format(argname="text") + r"))"
)


_token_separator = (TOKEN_STYLES["separator"], ":")


def _tokenize_inner(
    input_str: str,
    registry: Phonology,
) -> FormattedText:
    """Render tokens using the REPL styles for symbols and operators."""
    token_list = tokenize_str(input_str, registry)
    format_string_tuples = []
    for word in token_list:
        if not word.string:
            continue
        if not word.string.strip():
            format_string_tuples.append(("", ""))
        elif isinstance(word, Token):
            if (
                format_string_tuples
                and format_string_tuples[-1][0] != TOKEN_STYLES["operator"]
            ):
                format_string_tuples.append(_token_separator)
            format_string_tuples.append((TOKEN_STYLES["token"], word.string))
        elif isinstance(word, Pattern):
            if (
                format_string_tuples
                and format_string_tuples[-1][0] != TOKEN_STYLES["operator"]
            ):
                format_string_tuples.append(_token_separator)
            format_string_tuples.append((TOKEN_STYLES["group"], word.string))

        else:
            if (
                word.kind != "operator"
                and format_string_tuples
                and format_string_tuples[-1][0] != TOKEN_STYLES["operator"]
            ):
                format_string_tuples.append(_token_separator)
            format_string_tuples.append((TOKEN_STYLES[word.kind], word.string))
    return FormattedText(format_string_tuples)


def _retrieve_text(
    kwargs: dict,
    state: ProjectState,
) -> str:
    input_str = kwargs.get("text", None)
    if input_str is None:
        i = kwargs["index"]
        if i >= len(state.corpus.Text):
            raise KayinoError(f"Text index {i} does not exist")
        text = state.corpus.Text[i]
        input_str = text.string
    return input_str


def handle_tokenize(
    kwargs: dict[str, str | int], state: "ProjectState"
) -> tuple[FormattedText, "ProjectState"]:
    """Resolve a corpus index and render the existing phonology tokenizer."""

    return _tokenize_inner(_retrieve_text(kwargs, state), state.phonology), state
