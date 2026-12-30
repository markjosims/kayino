from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

import librosa
import soundfile as sf
from attrs import Converter, Factory, field, frozen
from loguru import logger

from kayino.models import CommandMeta, KayinoError, MalformedAudioError
from kayino.repl.captures import (
    arguments,
    capture_converters,
    floatnum_regex,
    index_or_uuid_arg,
    parse_text,
    text_regex,
)
from kayino.structs.declarations import reference, struct_options
from kayino.structs.item_hooks import resolve_reference_index
from kayino.validators import truthy_value

TextSource = Literal["user", "file"]

expected_samplerate = 16_000
expected_channels = 1
bit_depth = -16

_index_converter = capture_converters(index=int)


def _resolve_source_path(value: str | Path) -> str:
    """Require an existing source and return its JSON-compatible absolute path."""
    path = Path(value)
    try:
        return str(path.resolve(strict=True))
    except (OSError, RuntimeError) as error:
        raise KayinoError(f"Cannot resolve source path {path}: {error}") from error


def _text_added(item: "TextRecord") -> str:
    """Report the length of a newly added text."""
    return f"Added text ({len(item.string)} characters)"


@struct_options(
    aliases=(
        "Text",
        "TextRecord",
        "textrecord",
        "text",
        "txt",
    ),
    add=CommandMeta(
        pattern=text_regex.format(argname="string"),
        convert=capture_converters(string=parse_text),
        success=_text_added,
    ),
    remove=index_or_uuid_arg,
    convert=_index_converter,
    unique="string",
)
@frozen
class TextRecord:
    """Raw text and its user or file provenance."""

    # obligatory text+ provenance data
    string: str = truthy_value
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


def _audio_added(item: "AudioRecord") -> str:
    """Report the source and duration of a newly added recording."""
    return (
        f"Added audio record from file {item.source_value} "
        f"with length ({item.duration_s} seconds)"
    )


_text_reference = reference(
    TextRecord,
    text_id="_id",
)


@struct_options(
    aliases=(
        "AudioRecord",
        "Audio",
        "audiorecord",
        "audio",
    ),
    add=CommandMeta(
        pattern=(
            arguments(
                text_regex.format(argname="source_value"),
                floatnum_regex.format(argname="start_s") + "s(ec)?",
                floatnum_regex.format(argname="duration_s") + "s(ec)?",
            )
            + rf"(\s+text={index_or_uuid_arg})?"
        ),
        convert=capture_converters(
            start_s=float,
            duration_s=float,
            index=int,
        ),
        resolve=resolve_reference_index(_text_reference),
        success=_audio_added,
    ),
    remove=index_or_uuid_arg,
    convert=_index_converter,
    unique=(
        "source_value",
        "start_s",
        "duration_s",
    ),
)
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
    text_id: Annotated[str | None, _text_reference] = None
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


corpus_types = (
    TextRecord,
    AudioRecord,
)
