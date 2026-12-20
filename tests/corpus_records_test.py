"""Check corpus record defaults and internal UUID representations."""

import json
import wave
from pathlib import Path
from uuid import UUID

import pytest
from soundfile import LibsndfileError

from kayino.corpus.models import AudioRecord, TextRecord
from kayino.models import KayinoError

_TRANSLATIONS = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "corpus_translations.jsonl")
    .read_text()
    .splitlines()
]

_INVALID_AUDIO_SHAPES = [
    json.loads(line)
    for line in (
        Path(__file__).parent / "test_cases" / "audio_record_invalid_shapes.jsonl"
    )
    .read_text()
    .splitlines()
]


def _write_wav(
    source: Path,
    *,
    sample_rate: int = 16_000,
    channels: int = 1,
) -> None:
    """Write one second of 16-bit PCM silence."""
    with wave.open(
        str(source),
        "wb",
    ) as recording:
        recording.setnchannels(channels)
        recording.setsampwidth(2)
        recording.setframerate(sample_rate)
        recording.writeframes(bytes(sample_rate * channels * 2))


@pytest.mark.parametrize(
    "case",
    _TRANSLATIONS,
    ids=[case["id"] for case in _TRANSLATIONS],
)
def test_text_translation(case: dict) -> None:
    """Store a supplied translation and treat an empty one as unset."""
    record = TextRecord(
        "Example",
        **case["fields"],
    )
    assert record.translation == case["expected"]


def test_record_ids_and_optional_audio_fields(tmp_path: Path) -> None:
    """Both records have UUIDs and audio metadata defaults to unset."""
    text = TextRecord("Example")
    source = tmp_path / "file.wav"
    _write_wav(source)
    audio = AudioRecord(
        start_s=0.0,
        duration_s=1.0,
        source_value=str(source),
    )
    assert UUID(text._id).version == 4
    assert UUID(audio._id).version == 4
    assert audio.text_id is None
    assert audio.language is None
    assert audio.speaker is None


def test_audio_record_rejects_empty_wav(tmp_path: Path) -> None:
    """Reject an existing WAV path with no readable audio data."""
    source = tmp_path / "empty.wav"
    source.touch()
    with pytest.raises(LibsndfileError):
        AudioRecord(
            start_s=0.0,
            duration_s=1.0,
            source_value=str(source),
        )


@pytest.mark.parametrize(
    "case",
    _INVALID_AUDIO_SHAPES,
    ids=[case["id"] for case in _INVALID_AUDIO_SHAPES],
)
def test_audio_record_rejects_invalid_shape(
    tmp_path: Path,
    case: dict[str, str | int],
) -> None:
    """Reject readable audio with an unsupported sample rate or channel count."""
    source = tmp_path / "invalid_shape.wav"
    _write_wav(
        source,
        sample_rate=int(case["sample_rate"]),
        channels=int(case["channels"]),
    )
    with pytest.raises(KayinoError):
        AudioRecord(
            start_s=0.0,
            duration_s=0.5,
            source_value=str(source),
        )
