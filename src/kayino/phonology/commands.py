"""Tokenization command syntax; processing uses the existing REPL renderer."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from prompt_toolkit.formatted_text import FormattedText

from kayino.corpus.commands import _retrieve_text
from kayino.models import CommandMeta
from kayino.phonology.acceptor import tokenize_str
from kayino.phonology.core import apply_step, normalize
from kayino.phonology.models import (
    NormalizationStatus,
    NormStep,
    Pattern,
    Phonology,
    Token,
)
from kayino.phonology.selection import NoActiveSpecError, get_active_spec
from kayino.repl.captures import convert_captures, index, quoted, text, word
from kayino.repl.styles import TOKEN_STYLES
from kayino.structs.names import structname
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState

TOKENIZE_PATTERN = (
    r"((?P<verb>tokenize|tkz) \s+ "
    rf"({index.format(argname='index')}|{quoted.format(argname='text')}|{text.format(argname='text')}))"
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
        elif isinstance(
            word,
            (Token, Pattern),
        ):
            if (
                format_string_tuples
                and format_string_tuples[-1][0] != TOKEN_STYLES["operator"]
            ):
                format_string_tuples.append(_token_separator)
            format_string_tuples.append((TOKEN_STYLES["token"], word.string))
        else:
            if (
                word.kind != "operator"
                and format_string_tuples
                and format_string_tuples[-1][0] != TOKEN_STYLES["operator"]
            ):
                format_string_tuples.append(_token_separator)
            format_string_tuples.append((TOKEN_STYLES[word.kind], word.string))
    return FormattedText(format_string_tuples)


def handle_tokenize(
    kwargs: dict[str, str | int], state: "ProjectState"
) -> tuple[FormattedText, "ProjectState"]:
    """Resolve a corpus index and render the existing phonology tokenizer."""

    return _tokenize_inner(_retrieve_text(kwargs, state), state.phonology), state


def handle_process(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Normalize input with the active spec and render its licensing status."""
    input_str = _retrieve_text(
        kwargs,
        state,
    )
    spec = get_active_spec(state)
    if spec is None:
        raise NoActiveSpecError
    normalized, status, status_payload = normalize(
        text=input_str,
        spec=spec,
        registry=state.phonology,
    )
    formatted_tokens = _tokenize_inner(
        normalized,
        state.phonology,
    )
    status_message = _status_message(
        status=status,
        status_payload=status_payload,
    )
    result_message = formatted_tokens + [("", "\n"), status_message]
    result_message = FormattedText(result_message)
    return result_message, state


def _status_message(
    status: NormalizationStatus,
    status_payload: tuple[str, ...] | None,
) -> tuple[str, ...]:
    """Format a licensing status and its optional diagnostic payload."""
    if status == "licit":
        return (
            "",
            "Valid patterns:\n\t" + "\n\t".join(status_payload),
        )
    elif status == "illicit_token":
        return (
            "",
            "Invalid tokens\n\t" + "\n\t".join(status_payload),
        )
    return (
        "",
        "No pattern matched!",
    )


def handle_apply(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Apply one named normalization step to literal or stored text."""
    input_str = _retrieve_text(
        kwargs,
        state,
    )
    step = fetch_struct(
        struct_type_name=structname(NormStep),
        field="name",
        value=kwargs["name"],
        registry=state.phonology,
    )
    result = apply_step(
        step=step,
        text=input_str,
    )

    formatted_tokens = _tokenize_inner(
        result,
        state.phonology,
    )
    return formatted_tokens, state


commands = {
    ("tokenize",): CommandMeta(
        pattern=TOKENIZE_PATTERN,
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_tokenize,
    ),
    ("process",): CommandMeta(
        pattern=rf"((?P<verb>process|pro?c) \s+ ({index.format(argname='index')}|{quoted.format(argname='text')}|{text.format(argname='text')}))",
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_process,
    ),
    ("apply",): CommandMeta(
        pattern=rf"((?P<verb>apply|apl) \s+ {word.format(argname='name')} \s+ ({index.format(argname='index')}|{quoted.format(argname='text')}|{text.format(argname='text')}))",
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_apply,
    ),
}
