"""REPL commands that read or report on corpus records."""

from __future__ import annotations

from functools import lru_cache, partial
from time import perf_counter
from typing import TYPE_CHECKING

import jiwer
import numpy as np
from cattrs import structure
from espnet2.bin.s2t_inference import Speech2Text
from prompt_toolkit.formatted_text import FormattedText

from kayino.asr.models import TranscribeResult
from kayino.corpus.models import AudioRecord, TextRecord
from kayino.corpus.structs.audiorecord import read_audio
from kayino.models import CommandMeta
from kayino.repl.captures import (
    convert_captures,
    index,
    string,
)
from kayino.structs.names import structname
from kayino.structs.query import fetch_struct, get_collection

if TYPE_CHECKING:
    from kayino.project import ProjectState

_default_powsm_model = "espnet/powsm"

_shorthand_to_model = {
    "powsm": "espnet/powsm",
    "powsmctc": "espnet/powsm_ctc",
}


@lru_cache()
def _load_model(model_name):
    stt = Speech2Text.from_pretrained(
        model_name,
        device="cuda",
        lang_sym="<unk>",
        task_sym="<pr>",
    )
    return stt


def _transcribe_inner(
    samples: np.ndarray,
    model_name: str,
) -> tuple[str, float]:
    model = _load_model(model_name)

    start = perf_counter()
    pred = model(samples)
    end = perf_counter()
    elapsed = end - start

    pred_text = pred[0][0].split("<notimestamps>")[1].strip()
    pred_text = pred_text.replace("/", "")
    return pred_text, elapsed


def print_transcribe_result(result: TranscribeResult) -> str:
    result_message = result.hyp
    result_message += f"\nModel:\t{result.model_name}"
    result_message += f"\nTime:\t{result.wallclock_s:.4f}"
    result_message += f"\nRTFx:\t{result.rtfx:.4f}"
    if result.ref:
        result_message += f"\nRef:\t{result.ref}"
        if result.translation:
            result_message += f"\nTranslation:\t{result.translation}"
        result_message += f"\nCER:\t{result.cer:.4f}"
        result_message += f"\nWER:\t{result.wer:.4f}"
    return result_message


def handle_transcribe(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:

    model_name = kwargs.get(
        "model_name",
        _default_powsm_model,
    )
    model_name = _shorthand_to_model.get(
        model_name,
        model_name,
    )

    audio_records: tuple[AudioRecord, ...] = get_collection(
        state=state, struct_type=AudioRecord
    )
    current_audio: AudioRecord = audio_records[kwargs["index"]]
    samples = read_audio(current_audio)
    hyp, elapsed = _transcribe_inner(
        samples=samples,
        model_name=model_name,
    )
    result_kwargs = {
        "model_name": model_name,
        "hyp": hyp,
        "wallclock_s": elapsed,
        "rtfx": current_audio.duration_s / elapsed,
        "audio_id": current_audio._id,
    }

    if text_id := current_audio.text_id:
        ref = fetch_struct(
            struct_type_name=structname(TextRecord),
            field="_id",
            value=text_id,
            registry=state.corpus,
        )
        result_kwargs["ref"] = ref.string
        if ref.translation:
            result_kwargs["translation"] = ref.translation

        cer_value = jiwer.cer(ref.string, hyp)
        wer_value = jiwer.wer(ref.string, hyp)
        result_kwargs["cer"] = cer_value
        result_kwargs["wer"] = wer_value

    result = structure(result_kwargs, TranscribeResult)
    result_message = print_transcribe_result(result)

    return result_message, state


commands = {
    ("transcribe",): CommandMeta(
        pattern=rf"((?P<verb>transcribe) \s+ ({index.format(argname='index')}) \s+ ({string.format(argname='model_name')})?)",
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_transcribe,
    ),
}
