"""Corpus text commands with optional ordinary source provenance."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

import numpy as np
import soundfile as sf

from kayino.corpus.models import AudioRecord, TextRecord
from kayino.models import CommandMeta, StructMeta
from kayino.repl.captures import convert_captures, floatnum, index, text
from kayino.structs.add_hooks import index_to_id, unique_by

if TYPE_CHECKING:
    from kayino.project import ProjectState


def success(item: AudioRecord) -> str:
    """Describe the new record's size."""
    return f"Added audio record from file {item.source_value} with length ({item.duration_s} seconds)"


def text_index_to_uuid(
    kwargs: dict[str, Any],
    state: "ProjectState",
) -> dict[str, Any]:
    index = kwargs.pop("index", None)
    if index is None:
        return kwargs

    kwargs["text_id"] = index_to_id(
        state=state,
        index=index,
        foreign_type=TextRecord,
        id_field="_id",
    )
    return kwargs


def read_audio(
    audio_record: AudioRecord,
    dtype: str = "float64",
) -> np.ndarray:
    with sf.SoundFile(audio_record.source_value) as f:
        samplerate = f.samplerate

        start_frame = int(audio_record.start_s * samplerate)
        num_frames = int(audio_record.duration_s * samplerate)

        f.seek(start_frame)
        data = f.read(
            frames=num_frames,
            dtype=dtype,
        )
        data = data.flatten()

    return data


audio_meta = StructMeta(
    model=AudioRecord,
    aliases=(
        "AudioRecord",
        "Audio",
        "audiorecord",
        "audio",
    ),
    commands={
        ("add",): CommandMeta(
            pattern=text.format(argname="source_value")
            + r"\s+"
            + floatnum.format(argname="start_s")
            + "s(ec)?"
            + r"\s+"
            + floatnum.format(argname="duration_s")
            + "s(ec)?"
            + r"(\s+"
            + "text="
            + index.format(argname="index")
            + ")?",
            convert=partial(
                convert_captures,
                converters={
                    "start_s": float,
                    "duration_s": float,
                    "index": int,
                },
            ),
            resolve=text_index_to_uuid,
            success=success,
        ),
        ("remove",): CommandMeta(
            pattern=index.format(argname="index"),
            convert=partial(
                convert_captures,
                converters={"index": int},
            ),
        ),
        ("list",): CommandMeta(),
    },
    collection_checks=(
        partial(
            unique_by,
            struct_type=AudioRecord,
            fields=(
                "source_value",
                "start_s",
                "duration_s",
            ),
        ),
    ),
)
