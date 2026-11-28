"""Text insertion accepts free text and preserves provenance defaults."""

from kayino.corpus.models import Text
from kayino.models import StructMeta
from kayino.repl.argwords import TEXT


def success(item: Text) -> str:
    """Format the successful text insertion response."""
    return f"Added text {item.string}"


text_meta = StructMeta(
    model=Text,
    aliases=("text", "Text"),
    pattern=TEXT.format(argname="string"),
    item_checks=(),
    success=success,
)
