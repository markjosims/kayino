"""REPL commands that read or report on corpus records."""

from __future__ import annotations

from functools import lru_cache, partial
from typing import TYPE_CHECKING

import jiwer
import numpy as np
from espnet2.bin.s2t_inference import Speech2Text
from prompt_toolkit.formatted_text import FormattedText

from kayino.corpus.models import AudioRecord, TextRecord
from kayino.corpus.structs.audiorecord import read_audio
from kayino.models import CommandMeta
from kayino.repl.captures import (
    convert_captures,
    index,
)
from kayino.structs.names import structname
from kayino.structs.query import fetch_struct, get_collection

if TYPE_CHECKING:
    from kayino.project import ProjectState


@lru_cache(maxsize=1)
def _load_model():
    stt = Speech2Text.from_pretrained(
        "espnet/powsm",
        device="cpu",
        lang_sym="<unk>",
        task_sym="<pr>",
    )
    return stt


def _transcribe_inner(samples: np.ndarray):
    model = _load_model()
    pred = model(samples)
    pred_text = pred[0][0].split("<notimestamps>")[1].strip()
    pred_text = pred_text.replace("/", "")
    return pred_text


def handle_transcribe(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    audio_records: tuple[AudioRecord, ...] = get_collection(
        state=state, struct_type=AudioRecord
    )
    current_audio: AudioRecord = audio_records[kwargs["index"]]
    samples = read_audio(current_audio)
    pred = _transcribe_inner(samples)
    result = pred

    if text_id := current_audio.text_id:
        ref = fetch_struct(
            struct_type_name=structname(TextRecord),
            field="_id",
            value=text_id,
            registry=state.corpus,
        )
        result += f"\nRef: {ref.string}"
        if ref.translation:
            result += f"\nTranslation: {ref.translation}"
        cer_value = jiwer.cer(ref.string, pred)
        result += f"\nCER: {cer_value}"

    return result, state


commands = {
    ("transcribe",): CommandMeta(
        pattern=rf"((?P<verb>transcribe) \s+ ({index.format(argname='index')}))",
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_transcribe,
    ),
}
