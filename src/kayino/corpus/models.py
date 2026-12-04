from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import uuid4

import librosa
import soundfile as sf
from attrs import Converter, Factory, field, frozen

from kayino.models import KayinoError

TextSource = Literal["user", "file"]


def _resolve_source_path(value: str | Path) -> str:
    """Require an existing source and return its JSON-compatible absolute path."""
    path = Path(value)
    try:
        return str(path.resolve(strict=True))
    except (OSError, RuntimeError) as error:
        raise KayinoError(f"Cannot resolve source path {path}: {error}") from error


@frozen
class TextRecord:
    """Raw text and its user or file provenance."""

    # obligatory text+ provenance data
    string: str
    source_type: TextSource = "user"
    source_value: str = field(
        default=None,
        converter=Converter(
            lambda value, record: record._convert_source_value(value),
            takes_self=True,
        ),
    )
    _id: str = Factory(lambda: uuid4().hex)

    # optional labels
    translation: str | None = field(
        default=None,
        converter=lambda text: text if type(text) is str and text.strip() else None,
    )

    def _convert_source_value(self, value: str | Path | None) -> str:
        """Timestamp unspecified sources and resolve explicitly file-backed sources."""
        if value is None:
            return str(datetime.now())
        if self.source_type == "file":
            return _resolve_source_path(value)
        return str(value)


@lru_cache
def _audio_is_valid(self, attribute, value: str | Path):
    sf.read(value)


@frozen
class AudioRecord:
    """
    Audio snippet and any metadata or labels.
    No `source_type` field as `AudioRecord` is assumed
    to always derive from a file on disk.
    """

    # obligatory audio + provenance data
    source_value: str = field(converter=_resolve_source_path, validator=_audio_is_valid)
    start_s: float = field(factory=float)
    end_s: float = field(factory=float)

    # optional metadata / labels
    text_id: str | None = None
    language: str | None = None
    speaker: str | None = None
    _id: str = Factory(lambda: uuid4().hex)

    @start_s.validator
    def _validate_start(self, attribute, value: float):
        if value < 0:
            raise ValueError
        duration = librosa.get_duration(path=self.source_value)
        if value > duration:
            raise ValueError

    @end_s.validator
    def _validate_end(self, attribute, value: float):
        if value < 0:
            raise ValueError
        if value <= self.start_s:
            raise ValueError
        duration = librosa.get_duration(path=self.source_value)
        if value > duration:
            raise ValueError


@frozen
class Corpus:
    """Ordered text records belonging to a project."""

    textrecord: tuple[TextRecord, ...] = ()
    audiorecord: tuple[AudioRecord, ...] = ()
