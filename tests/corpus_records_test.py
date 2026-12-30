"""Check corpus record defaults and internal UUID representations."""

import json
import wave
from pathlib import Path
from uuid import UUID

import pytest
from soundfile import LibsndfileError

from kayino.corpus.models import AudioRecord, TextRecord
from kayino.models import KayinoError, StructDependencyError, StructNotFoundError
from kayino.project import ProjectState, handle_load, handle_save
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar
from kayino.structs.engine import add, remove, update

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


def test_audio_text_index_resolves_to_a_stable_reference(tmp_path: Path) -> None:
    """Resolve the index once and protect the linked text after a save and load."""
    source = tmp_path / "file.wav"
    _write_wav(source)
    earlier = TextRecord("Earlier")
    linked = TextRecord("Linked")
    state = ProjectState(
        textrecord=(
            earlier,
            linked,
        )
    )
    grammar = create_grammar()
    _, rejected = repl_turn(
        f"add audio {source} 0s 1s text=2",
        state,
        grammar,
    )
    assert rejected is state

    _, state = repl_turn(
        f"add audio {source} 0s 1s text=1",
        state,
        grammar,
    )
    assert state.audiorecord[0].text_id == linked._id
    _, state = remove(
        earlier,
        state,
    )
    path = {"path": str(tmp_path / "project.json")}
    handle_save(
        path,
        state,
    )
    _, restored = handle_load(
        path,
        ProjectState(),
    )
    assert restored.audiorecord[0].text_id == restored.textrecord[0]._id == linked._id
    with pytest.raises(StructDependencyError):
        remove(
            restored.textrecord[0],
            restored,
        )


def test_backend_audio_text_reference_is_optional(tmp_path: Path) -> None:
    """Accept an unset link and require a valid text ID on both add and update."""
    source = tmp_path / "file.wav"
    _write_wav(source)
    fields = {
        "source_value": str(source),
        "duration_s": 1.0,
    }
    linked = TextRecord("Linked")
    state = ProjectState(textrecord=(linked,))
    with pytest.raises(StructNotFoundError):
        add(
            AudioRecord,
            {
                **fields,
                "text_id": "missing",
            },
            state,
        )

    clip, state = add(
        AudioRecord,
        fields,
        state,
    )
    assert clip.text_id is None
    with pytest.raises(StructNotFoundError):
        update(
            clip,
            {"text_id": "missing"},
            state,
        )

    clip, state = update(
        clip,
        {"text_id": linked._id},
        state,
    )
    clip, state = update(
        clip,
        {"text_id": None},
        state,
    )
    assert clip.text_id is None
    _, state = remove(
        linked,
        state,
    )
    assert state.textrecord == ()
    assert state.audiorecord == (clip,)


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


_UUID_PREFIX_CASES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "corpus_uuid_prefixes.jsonl")
    .read_text()
    .splitlines()
]


@pytest.mark.parametrize(
    "case",
    _UUID_PREFIX_CASES,
    ids=[case["id"] for case in _UUID_PREFIX_CASES],
)
def test_corpus_uuid_prefixes(
    case: dict,
    tmp_path: Path,
) -> None:
    """Resolve UUID selectors by collection and preserve state on rejection."""
    source = tmp_path / "file.wav"
    _write_wav(source)
    linked = TextRecord(
        "Linked",
        id="1abc" + "0" * 28,
    )
    other = TextRecord(
        "Other",
        id="123" + "0" * 29,
    )
    audio = AudioRecord(
        source_value=str(source),
        start_s=0.5,
        duration_s=0.5,
        id=linked._id,
    )
    state = ProjectState(
        textrecord=(
            linked,
            other,
        ),
        audiorecord=(audio,),
    )
    grammar = create_grammar()
    for command in case.get("before", []):
        _, state = repl_turn(
            command,
            state,
            grammar,
        )
    message, candidate = repl_turn(
        case["command"].format(source=source),
        state,
        grammar,
    )
    if error := case.get("error"):
        assert isinstance(message, str)
        assert error in message
        assert candidate is state
        return

    assert [text.string for text in candidate.textrecord] == case["text"]
    assert len(candidate.audiorecord) == case["audio"]
    if case.get("linked"):
        assert candidate.audiorecord[-1].text_id == other._id
