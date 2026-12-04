"""Check corpus record defaults and internal UUID representations."""

import json
import wave
from pathlib import Path
from uuid import UUID

import pytest
from soundfile import LibsndfileError

from kayino.corpus.models import AudioRecord, TextRecord

_TRANSLATIONS = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "corpus_translations.jsonl")
    .read_text()
    .splitlines()
]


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
    sample_rate = 8000
    with wave.open(
        str(source),
        "wb",
    ) as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(sample_rate)
        recording.writeframes(bytes(sample_rate * 2))
    audio = AudioRecord(
        start_s=0.0,
        end_s=1.0,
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
            end_s=1.0,
            source_value=str(source),
        )
