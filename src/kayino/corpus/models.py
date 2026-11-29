from datetime import datetime
from typing import Literal

from attrs import Factory, frozen

TextSource = Literal["user", "file"]


@frozen
class Text:
    """Raw text and its user or file provenance."""

    string: str
    source_type: TextSource = "user"
    source_value: str = Factory(lambda: str(datetime.now()))


TextRecord = Text


@frozen
class Corpus:
    """Ordered text records belonging to a project."""

    text: tuple[TextRecord, ...] = ()
