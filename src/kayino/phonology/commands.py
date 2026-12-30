"""Tokenization command syntax; processing uses the existing REPL renderer."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from prompt_toolkit.formatted_text import FormattedText

from kayino.corpus.shared import retrieve_text
from kayino.models import CommandMeta
from kayino.phonology.core import normalize, tokenize_and_format
from kayino.phonology.models import (
    NoActiveSpecError,
    NormalizationStatus,
    get_active_spec,
)
from kayino.repl.captures import (
    convert_captures,
    index_regex,
    quoted_regex,
    text_regex,
)

if TYPE_CHECKING:
    from kayino.project import ProjectState


TOKENIZE_PATTERN = (
    r"((?P<verb>tokenize|tkz) \s+ "
    rf"({index_regex.format(argname='index')}|{quoted_regex.format(argname='text')}|{text_regex.format(argname='text')}))"
)


def handle_tokenize(
    kwargs: dict[str, str | int], state: "ProjectState"
) -> tuple[FormattedText, "ProjectState"]:
    """Resolve a corpus index and render the existing phonology tokenizer."""

    return tokenize_and_format(retrieve_text(kwargs, state), state.symbol), state


def handle_process(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Normalize input with the active spec and render its licensing status."""
    input_str = retrieve_text(
        kwargs,
        state,
    )
    spec = get_active_spec(state)
    if spec is None:
        raise NoActiveSpecError

    result_messages = []
    for word in input_str.split(" "):
        normalized = normalize(
            word=word,
            spec=spec,
            state=state,
        )
        formatted_tokens = tokenize_and_format(
            normalized.word,
            state.symbol,
        )
        status_message = _status_message(
            status=normalized.status,
            status_payload=normalized.payload,
        )

        result_messages.extend(formatted_tokens)
        result_messages.append(status_message)
        result_messages.append(("", "\n"))
    formatted_result = FormattedText(result_messages)
    return formatted_result, state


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
        pattern=rf"((?P<verb>process|pro?c) \s+ ({index_regex.format(argname='index')}|{quoted_regex.format(argname='text')}|{text_regex.format(argname='text')}))",
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_process,
    ),
}
