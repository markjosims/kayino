from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import soundfile as sf

from kayino.models import KayinoError

if TYPE_CHECKING:
    from kayino.corpus.models import AudioRecord
    from kayino.project import ProjectState


def read_audio(
    audio_record: AudioRecord,
    dtype: str = "float64",
) -> np.ndarray:
    """Read the frames of a record in its declared time interval."""
    with sf.SoundFile(audio_record.source_value) as source:
        source.seek(int(audio_record.start_s * source.samplerate))
        return source.read(
            frames=int(audio_record.duration_s * source.samplerate),
            dtype=dtype,
        ).flatten()


def retrieve_text(
    kwargs: dict,
    state: ProjectState,
) -> str:
    """Resolve a zero-based corpus index or return the literal input."""
    input_str = kwargs.get(
        "text",
        None,
    )
    if input_str is None:
        i = kwargs["index"]
        if i >= len(state.textrecord):
            raise KayinoError(f"Text index {i} does not exist")
        text = state.textrecord[i]
        input_str = text.string
    return input_str
