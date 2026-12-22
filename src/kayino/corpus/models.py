from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import uuid4

import librosa
import soundfile as sf
from attrs import Converter, Factory, field, frozen
from loguru import logger

from kayino.models import KayinoError, MalformedAudioError
from kayino.validators import nonempty_string

TextSource = Literal["user", "file"]

expected_samplerate = 16_000
expected_channels = 1
bit_depth = -16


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
    string: str = nonempty_string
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
    with sf.SoundFile(value) as f:
        samplerate = f.samplerate
        channels = f.channels

        if samplerate != expected_samplerate:
            logger.exception(
                f"Expected samplerate {expected_samplerate}, got {samplerate}."
            )
            raise MalformedAudioError

        if channels != expected_channels:
            logger.exception(f"Expected {expected_channels} channels, got {channels}.")
            raise MalformedAudioError


@frozen
class AudioRecord:
    """
    Audio snippet and any metadata or labels.
    No `source_type` field as `AudioRecord` is assumed
    to always derive from a file on disk.
    """

    # obligatory audio + provenance data
    source_value: str = field(
        converter=_resolve_source_path,
        validator=_audio_is_valid,
    )
    start_s: float = field(factory=float)
    duration_s: float = field(factory=float)

    # optional metadata / labels
    text_id: str | None = None
    language: str | None = None
    speaker: str | None = None
    _id: str = Factory(lambda: uuid4().hex)

    @start_s.validator
    def _validate_start(self, attribute, value: float):
        if value < 0:
            raise ValueError
        source_duration = librosa.get_duration(path=self.source_value)
        if value > source_duration:
            raise ValueError

    @duration_s.validator
    def _validate_end(self, attribute, value: float):
        if value <= 0:
            raise ValueError
        source_duration = librosa.get_duration(path=self.source_value)
        if self.start_s + value > source_duration:
            raise ValueError


@frozen
class Corpus:
    """Ordered text records belonging to a project."""

    textrecord: tuple[TextRecord, ...] = ()
    audiorecord: tuple[AudioRecord, ...] = ()
