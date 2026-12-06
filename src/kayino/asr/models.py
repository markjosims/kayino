from attrs import frozen


@frozen
class TranscribeResult:
    model_name: str
    audio_id: str
    hyp: str

    wallclock_s: float
    rtfx: float

    ref: str | None = None
    translation: str | None = None
    wer: float | None = None
    cer: float | None = None
