"""Tokenization command syntax; processing uses the existing REPL renderer."""
from typing import TYPE_CHECKING

from prompt_toolkit.formatted_text import FormattedText

from kayino.repl.argwords import TEXT

if TYPE_CHECKING:
    from kayino.project import ProjectState

TOKENIZE_PATTERN = (r'((?P<verb>tokenize|tkz) \s+ '
                    r'((?P<index>\d+)|"(?P<text>[^"]*)"|'
                    + TEXT.format(argname='text') + r'))')

def handle_tokenize(
    kwargs: dict[str, str | int], state: "ProjectState"
) -> tuple[FormattedText, "ProjectState"]:
    """Resolve a corpus index and render the existing phonology tokenizer."""
    from kayino.repl.commands import _retrieve_text, _tokenize_inner
    return _tokenize_inner(_retrieve_text(kwargs, state), state.registry), state
