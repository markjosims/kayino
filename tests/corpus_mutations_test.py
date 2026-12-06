"""Exercise corpus invariants through backend operations and REPL commands."""

import csv
import json
import wave
from pathlib import Path
from typing import NotRequired, TypedDict

import pytest

from kayino.corpus.commands import handle_read
from kayino.corpus.models import AudioRecord, Corpus, TextRecord
from kayino.models import CorpusReadError, DuplicateStructError, KayinoError
from kayino.project import ProjectState, handle_load, handle_save
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar
from kayino.structs.engine import add, remove

_AUDIO_REJECTIONS = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "audio_record_rejections.jsonl")
    .read_text()
    .splitlines()
]

_AUDIO_TEXT_INDICES = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "audio_text_indices.jsonl")
    .read_text()
    .splitlines()
]

_READ_FORMATS = [
    json.loads(line)
    for line in (Path(__file__).parent / "test_cases" / "corpus_read_formats.jsonl")
    .read_text()
    .splitlines()
]

_MISSING_AUDIO_BOUNDS = [
    json.loads(line)
    for line in (
        Path(__file__).parent / "test_cases" / "corpus_read_missing_audio_bounds.jsonl"
    )
    .read_text()
    .splitlines()
]


class ReadFormat(TypedDict):
    """Describe a structured input format for the read command."""

    id: str
    suffix: str
    delimiter: NotRequired[str]


@pytest.fixture
def wav_source(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    """Create a 21-second 16 kHz mono PCM WAV and allow commands to use its relative path."""
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "file.wav"
    sample_rate = 16_000
    with wave.open(
        str(path),
        "wb",
    ) as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(sample_rate)
        recording.writeframes(bytes(21 * sample_rate * 2))
    return path


def test_project_round_trip_preserves_corpus_fields(wav_source: Path) -> None:
    """Save and reload both UUIDs, their link, and free-text metadata."""
    text = TextRecord(
        "Example",
        translation="A translation",
    )
    audio = AudioRecord(
        start_s=0.0,
        duration_s=21.0,
        source_value=str(wav_source),
        text_id=text._id,
        language="Tira (local label)",
        speaker="Speaker 01 / session A",
    )
    state = ProjectState(
        corpus=Corpus(
            textrecord=(text,),
            audiorecord=(audio,),
        )
    )
    project_path = str(wav_source.with_name("project.json"))
    handle_save(
        {"path": project_path},
        state,
    )
    _, restored = handle_load(
        {"path": project_path},
        ProjectState(),
    )
    assert restored.corpus == state.corpus
    assert restored.corpus.textrecord[0]._id == text._id
    assert restored.corpus.audiorecord[0]._id == audio._id
    assert restored.corpus.audiorecord[0].text_id == restored.corpus.textrecord[0]._id


def test_audio_repl_resolves_text_index_and_preserves_links(wav_source: Path) -> None:
    """Two clips can reference the same text and survive an index shift."""
    texts = (
        TextRecord("first"),
        TextRecord("second"),
        TextRecord("third"),
    )
    state = ProjectState(corpus=Corpus(textrecord=texts))
    grammar = create_grammar()
    _, state = repl_turn(
        "add audio file.wav 0.1s 20.5s text=2",
        state,
        grammar,
    )
    _, state = repl_turn(
        "add audio file.wav 0s 21s text=2",
        state,
        grammar,
    )
    first, second = state.corpus.audiorecord
    assert first.source_value == str(wav_source.resolve())
    assert first.start_s == 0.1
    assert first.duration_s == 20.5
    assert second.start_s == 0.0
    assert second.duration_s == 21.0
    assert first.text_id == second.text_id == texts[2]._id

    _, state = remove(
        texts[0],
        state,
    )
    assert state.corpus.textrecord[1]._id == first.text_id
    assert state.corpus.audiorecord == (
        first,
        second,
    )
    with pytest.raises(KayinoError):
        remove(
            texts[2],
            state,
        )


@pytest.mark.parametrize(
    "case",
    _AUDIO_TEXT_INDICES,
    ids=[case["id"] for case in _AUDIO_TEXT_INDICES],
)
def test_audio_repl_rejects_out_of_bounds_text_index(
    wav_source: Path,
    case: dict,
) -> None:
    """Reject invalid positions without adding a clip or linking the last text."""
    state = ProjectState(corpus=Corpus(textrecord=(TextRecord("only text"),)))
    message, updated = repl_turn(
        case["command"],
        state,
        create_grammar(),
    )
    assert updated == state
    assert "index" in str(message).lower() or (
        case["id"] == "negative-index" and message == "Could not parse command!"
    )


def test_backend_rejects_duplicate_text_string() -> None:
    """A different translation cannot make the same stored string unique."""
    _, state = add(
        TextRecord,
        {"string": "Example"},
        ProjectState(),
    )
    with pytest.raises(KayinoError):
        add(
            TextRecord,
            {
                "string": "Example",
                "translation": "Different metadata",
            },
            state,
        )


def test_backend_rejects_duplicate_audio_clip(wav_source: Path) -> None:
    """Relative and absolute paths to the same file identify the same clip."""
    fields = {
        "source_value": "file.wav",
        "start_s": 0.0,
        "duration_s": 1.0,
    }
    audio, state = add(
        AudioRecord,
        fields,
        ProjectState(),
    )
    assert audio.source_value == str(wav_source.resolve())
    assert audio.text_id is None
    with pytest.raises(KayinoError):
        add(
            AudioRecord,
            {
                **fields,
                "source_value": str(wav_source.resolve()),
                "speaker": "Different metadata",
            },
            state,
        )


@pytest.mark.parametrize(
    "case",
    _AUDIO_REJECTIONS,
    ids=[case["id"] for case in _AUDIO_REJECTIONS],
)
def test_backend_rejects_invalid_audio(
    wav_source: Path,
    case: dict,
) -> None:
    """Reject invalid time ranges and missing files through the backend API."""
    with pytest.raises(KayinoError):
        add(
            AudioRecord,
            {
                "source_value": case["path"],
                "start_s": case["start"],
                "duration_s": case["duration"],
            },
            ProjectState(),
        )


@pytest.mark.parametrize(
    "case",
    _READ_FORMATS,
    ids=[case["id"] for case in _READ_FORMATS],
)
def test_read_imports_struct_fields_and_merges_linked_texts(
    capsys,
    wav_source: Path,
    case: ReadFormat,
) -> None:
    """Import exact fields, link shared texts, and warn about unused columns."""
    source = wav_source.with_name("corpus" + case["suffix"])
    rows: list[dict[str, str | float]] = [
        {
            "text": "Text only",
            "translation": "Translation, with a comma",
        },
        {
            "text": "Shared text",
            "translation": "Shared translation",
            "audio": wav_source.name,
            "start_s": 0.1,
            "duration_s": 1.5,
            "language": "Tira (local label)",
            "speaker": "Speaker A",
        },
        {
            "text": "Shared text",
            "translation": "Shared translation",
            "audio": wav_source.name,
            "start_s": 2.0,
            "duration_s": 3.0,
            "speaker": "Speaker B",
        },
        {
            "String": "Wrong case",
            "Language": "Wrong case",
            "audio": wav_source.name,
            "start_s": 4.0,
            "duration_s": 5.0,
        },
    ]
    if "delimiter" in case:
        with source.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=list(dict.fromkeys(field for row in rows for field in row)),
                delimiter=case["delimiter"],
            )
            writer.writeheader()
            writer.writerows(rows)
    else:
        content = (
            json.dumps(rows)
            if case["suffix"] == ".json"
            else "".join(json.dumps(row) + "\n" for row in rows)
        )
        source.write_text(
            content,
            encoding="utf-8",
        )

    message, state = repl_turn(
        f"read {source.name}",
        ProjectState(),
        create_grammar(),
    )
    assert len(state.corpus.textrecord) == 2, message
    warning = capsys.readouterr().out
    assert "unused columns" in warning.lower()
    assert "String" in warning
    assert "Language" in warning
    texts = {item.string: item for item in state.corpus.textrecord}
    assert texts["Text only"].translation == "Translation, with a comma"
    shared = texts["Shared text"]
    assert shared.translation == "Shared translation"

    assert len(state.corpus.audiorecord) == 3, message
    clips = {clip.start_s: clip for clip in state.corpus.audiorecord}
    assert all(
        clip.source_value == str(wav_source.resolve()) for clip in clips.values()
    )
    assert clips[0.1].duration_s == 1.5
    assert clips[0.1].language == "Tira (local label)"
    assert clips[0.1].speaker == "Speaker A"
    assert clips[2.0].duration_s == 3.0
    assert clips[2.0].speaker == "Speaker B"
    assert clips[0.1].text_id == clips[2.0].text_id == shared._id
    assert clips[4.0].duration_s == 5.0
    assert clips[4.0].text_id is None
    assert clips[4.0].language is None


def test_read_rejects_conflicting_translations(tmp_path: Path) -> None:
    """Reject duplicate text rows carrying different nonempty translations."""
    source = tmp_path / "conflicting_translations.csv"
    source.write_text(
        "text,translation\nShared text,First translation\nShared text,Second translation\n",
        encoding="utf-8",
    )

    with pytest.raises(DuplicateStructError):
        handle_read(
            {"text": str(source)},
            ProjectState(),
        )


@pytest.mark.parametrize(
    "case",
    _MISSING_AUDIO_BOUNDS,
    ids=[case["id"] for case in _MISSING_AUDIO_BOUNDS],
)
def test_read_rejects_audio_with_missing_bounds(
    wav_source: Path,
    case: dict,
) -> None:
    """Reject an audio row when either required timestamp is absent."""
    source = wav_source.with_name("missing_bounds.json")
    row = {
        "audio": str(wav_source),
        **case["fields"],
    }
    source.write_text(
        json.dumps([row]),
        encoding="utf-8",
    )

    with pytest.raises(CorpusReadError):
        handle_read(
            {"text": str(source)},
            ProjectState(),
        )
