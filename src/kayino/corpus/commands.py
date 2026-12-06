"""REPL commands that read or report on corpus records."""

from __future__ import annotations

import unicodedata
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import numpy as np
import pandas as pd
import pygame
from attrs import evolve
from prompt_toolkit.formatted_text import FormattedText
from tqdm import tqdm

from kayino.constants import MAX_OUTPUT_STRINGS
from kayino.corpus.models import (
    AudioRecord,
    TextRecord,
    bit_depth,
    expected_channels,
    expected_samplerate,
)
from kayino.corpus.structs.audiorecord import read_audio
from kayino.models import (
    CommandMeta,
    CorpusReadError,
    DuplicateStructError,
    KayinoError,
)
from kayino.phonology.core import (
    intersect_pattern,
    normalize,
    normalize_sentence,
    summarize_corpus,
)
from kayino.phonology.prebuilt import universal_preproc
from kayino.phonology.selection import NoActiveSpecError, get_active_spec
from kayino.repl.captures import (
    convert_captures,
    index,
    pattern_string,
    quoted,
    string,
    text,
)
from kayino.repl.render import _rich_table, _unicode_point
from kayino.repl.styles import STATUS_STYLES, TOKEN_STYLES
from kayino.structs.names import structname
from kayino.structs.query import get_collection, get_structs

if TYPE_CHECKING:
    from kayino.project import ProjectState

_pygame_dtype = "int16"


def _retrieve_text(
    kwargs: dict,
    state: "ProjectState",
) -> str:
    """Resolve a zero-based corpus index or return the literal input."""
    input_str = kwargs.get(
        "text",
        None,
    )
    if input_str is None:
        i = kwargs["index"]
        if i >= len(state.corpus.textrecord):
            raise KayinoError(f"Text index {i} does not exist")
        text = state.corpus.textrecord[i]
        input_str = text.string
    return input_str


_text_rows = (
    "text",
    "translation",
)
_audio_rows = (
    "audio",
    "start_s",
    "duration_s",
    "language",
    "speaker",
)


def coerce_doc(filepath: str) -> pd.DataFrame:
    filepath = Path(filepath)
    if filepath.suffix == ".txt":
        data = {"text": filepath.read_text().splitlines()}
        return pd.DataFrame(data)
    elif filepath.suffix == ".csv":
        df = pd.read_csv(
            filepath,
        )
    elif filepath.suffix == ".tsv":
        df = pd.read_csv(
            filepath,
            sep="\t",
        )
    elif filepath.suffix == ".json":
        df = pd.read_json(filepath)
    elif filepath.suffix == ".jsonl":
        df = pd.read_json(
            filepath,
            lines=True,
        )
    else:
        raise ValueError(f"Unrecognized filetype {filepath}")

    extra_columns = set(df.columns) - set(_text_rows + _audio_rows)
    if extra_columns:
        print(f"File {filepath} contains unused columns {extra_columns}")

    keep_columns = set(df.columns) - extra_columns
    return df[list(keep_columns)]


def dedup_texts(df: pd.DataFrame) -> pd.DataFrame:
    text_df = df.dropna(subset=("text",))
    if "translation" in text_df.columns:
        deduped = text_df.drop_duplicates(
            [
                "text",
                "translation",
            ]
        )
        if len(deduped.text.unique()) < len(deduped):
            raise DuplicateStructError(
                "Duplicate texts must have same value for translation."
            )
        return deduped
    return text_df.drop_duplicates("text")


def coerce_audio_row(row: dict) -> AudioRecord:
    kwargs = {
        "source_value": row["audio"],
        "start_s": row["start_s"],
        "duration_s": row["duration_s"],
    }
    for text_col in (
        "language",
        "speaker",
        "text_id",
    ):
        if value := row.get(text_col, None):
            if isinstance(value, float):
                continue
            kwargs[text_col] = value

    return AudioRecord(**kwargs)


def handle_read(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    """Read a file and append all its text records in one operation."""
    filepath = kwargs["text"]
    try:
        Path(filepath).read_text().splitlines()
    except (OSError, UnicodeError) as error:
        raise KayinoError(f"{filepath}: {error}") from error

    df = coerce_doc(filepath)
    if "text" in df.columns:
        deduped = dedup_texts(df)
        if "translation" not in df.columns:
            texts = [
                TextRecord(
                    string=universal_preproc(line),
                    source_type="file",
                    source_value=filepath,
                )
                for line in deduped.text.values
            ]
        else:
            texts = [
                TextRecord(
                    string=universal_preproc(line),
                    translation=translation,
                    source_type="file",
                    source_value=filepath,
                )
                for line, translation in zip(
                    deduped.text.values, deduped.translation.values
                )
            ]
        text_to_id = {text.string: text._id for text in texts}
        df["text_id"] = df.text.map(text_to_id)
        new_text_array = state.corpus.textrecord + tuple(texts)
        state = evolve(
            state,
            corpus=evolve(
                state.corpus,
                textrecord=new_text_array,
            ),
        )
    else:
        texts = ()
    if "audio" in df.columns:
        if ("start_s" not in df.columns) or ("duration_s" not in df.columns):
            raise CorpusReadError
        audio_df = df.dropna(
            subset=(
                "audio",
                "start_s",
                "duration_s",
            )
        )
        audios = audio_df.apply(
            coerce_audio_row,
            axis=1,
        )
        audios = audios.values
        new_audio_array = state.corpus.audiorecord + tuple(audios)
        state = evolve(
            state,
            corpus=evolve(
                state.corpus,
                audiorecord=new_audio_array,
            ),
        )
    else:
        audios = ()
    return f"Read {len(texts)} texts and {len(audios)} audios...", state


def handle_oov(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    """Report unlicensed texts, out-of-inventory tokens, or a corpus summary."""
    if "report" in kwargs:
        spec = get_active_spec(state)
        if spec is None:
            raise NoActiveSpecError

        report = summarize_corpus(
            (text.string for text in state.corpus.textrecord),
            spec,
            state.phonology,
        )
        return (
            f"Corpus report for {spec.name}\n"
            f"OOV character occurrences: {report.oov_occurrences}\n"
            f"Distinct OOV characters: {report.distinct_oov_characters}\n"
            f"Licit texts: {report.licit}\n"
            f"Texts with OOV tokens: {report.illicit_token}\n"
            f"Texts with FSA compilation errors: {report.compilation_error}\n"
            f"Texts with illicit patterns: {report.illicit_pattern}",
            state,
        )

    processed = _process_all_texts(
        state,
        start=kwargs.get(
            "index",
            0,
        ),
    )

    oov_type: Literal["token", "text"] = kwargs.get(
        "oov_type",
        "token",
    )
    return_type: Literal["first", "all"] = kwargs.get(
        "return_type",
        "first",
    )

    if oov_type == "token":
        if return_type == "all":
            oov_tokens = "".join(
                token
                for sentence in processed
                for word in sentence
                for token in (word.payload or [])
                if word.status == "illicit_token"
            )
        elif return_type == "first":
            oov_tokens = next(
                (
                    token
                    for sentence in processed
                    for word in sentence
                    for token in (word.payload or [])
                    if word.status == "illicit_token"
                ),
                "",
            )
        else:
            raise ValueError(f"Invalid {return_type}")
        if not oov_tokens:
            return FormattedText(
                [(STATUS_STYLES.success.value, "No OOV tokens found.")]
            ), state
        formatted = []
        oov_tokens = set(oov_tokens)
        for char in oov_tokens:
            formatted.append((TOKEN_STYLES.oov, char))
            formatted.append(("", "\t"))
            formatted.append(("", _unicode_point(char)))
            formatted.append(("", "\t"))
            formatted.append(("", unicodedata.name(char)))
            formatted.append(("", "\n"))
        return FormattedText(formatted), state

    if oov_type == "text":
        matches = (
            word.word
            for sentence in processed
            for word in sentence
            if word.status != "licit"
        )
        if return_type == "all":
            oov_texts = tuple(matches)
        elif return_type == "first":
            first_match = next(
                matches,
                None,
            )
            oov_texts = () if first_match is None else (first_match,)
        else:
            raise ValueError(f"Invalid {return_type=}")
        if not oov_texts:
            return FormattedText(
                [(STATUS_STYLES.success.value, "No non-licit texts found.")]
            ), state
        return FormattedText([(TOKEN_STYLES.oov.value, "\n".join(oov_texts))]), state

    raise ValueError(f"Invalid {oov_type=}")


def _process_all_texts(
    state: "ProjectState",
    start: int = 0,
) -> tqdm:
    """Normalize corpus records from the requested start index."""
    spec = get_active_spec(state)
    if spec is None:
        raise NoActiveSpecError

    processed = tqdm(
        (
            normalize_sentence(
                text.string,
                spec,
                state.phonology,
            )
            for text in state.corpus.textrecord[start:]
        ),
        total=len(state.corpus.textrecord),
        initial=start,
    )
    return processed


def handle_nonascii(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    """Tabulate non-ASCII characters from raw or normalized corpus data."""
    target: Literal["raw", "processed"] = kwargs.get(
        "target",
        "processed",
    )
    if target == "processed":
        processed = _process_all_texts(state)
        texts = [word.word for sentence in processed for word in sentence]
    elif target == "raw":
        texts = [text.string for text in state.corpus.textrecord]
    else:
        raise ValueError(f"Invalid {target=}")

    joined = "".join(texts)
    chars = set(joined)
    is_nonascii = lambda c: not c.isascii()
    nonascii = tuple(
        filter(
            is_nonascii,
            chars,
        )
    )
    rows = [(char, _unicode_point(char), unicodedata.name(char)) for char in nonascii]
    cols = ["Character", "Unicode point", "Name"]
    title = f"{target.upper()} non-ascii characters"
    return _rich_table(
        title=title,
        cols=cols,
        rows=rows,
    ), state


def handle_look_unicode(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    """Display code points and Unicode names for the selected text."""
    text = _retrieve_text(
        kwargs,
        state,
    )
    target: Literal["raw", "processed"] = kwargs.get(
        "target",
        "processed",
    )
    if target == "processed":
        spec = get_active_spec(state)
        if spec is None:
            raise NoActiveSpecError
        text = " ".join(
            word.word
            for word in normalize_sentence(
                text=text,
                spec=spec,
                registry=state.phonology,
            )
        )

    rows = [(char, _unicode_point(char), unicodedata.name(char)) for char in text]
    cols = ["Character", "Unicode point", "Name"]
    title = f"{target.upper()} character unicode data"
    return _rich_table(
        title=title,
        cols=cols,
        rows=rows,
    ), state


def handle_search(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    """Find stored texts containing the literal query."""
    query = kwargs["query"]
    hits = []
    for text in state.corpus.textrecord:
        if query in text.string:
            hits.append(text.string)
        if len(hits) >= MAX_OUTPUT_STRINGS:
            break
    return "\n".join(hits), state


def handle_play(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    audio_records = get_collection(state=state, struct_type=AudioRecord)
    current_audio = audio_records[kwargs["index"]]
    samples = read_audio(current_audio, dtype=_pygame_dtype)
    pygame.mixer.init(
        frequency=expected_samplerate,
        channels=expected_channels,
        size=bit_depth,
    )
    sound = pygame.sndarray.make_sound(samples)
    sound.play()

    return "Playing audio...", state


def handle_filter(
    kwargs: dict[str, str],
    state: "ProjectState",
) -> tuple[FormattedText | str, "ProjectState"]:
    """Intersect a pattern with a literal target or the normalized corpus."""
    pattern = kwargs["pattern"]
    target = kwargs.get(
        "target",
        None,
    )

    if target is None:
        result = []
        for sentence in _process_all_texts(state):
            for normalized in sentence:
                try:
                    curr_result = intersect_pattern(
                        target=normalized.word,
                        pattern=pattern,
                        registry=state.phonology,
                    )
                    result.extend(curr_result)
                except Exception as e:
                    print(e)
                    continue

                if len(result) >= MAX_OUTPUT_STRINGS:
                    break
            result = result[:MAX_OUTPUT_STRINGS]

    else:
        result = intersect_pattern(
            target=target,
            pattern=pattern,
            registry=state.phonology,
        )
    return "\n".join(result), state


commands = {
    ("read",): CommandMeta(
        pattern=rf"((?P<verb>read) \s+ {text.format(argname='text')})",
        handler=handle_read,
    ),
    ("oov",): CommandMeta(
        pattern=(
            r"((?P<verb>oov) (\s+(?P<report>report)|"
            r"(\s+(?P<oov_type>text|token))? (\s+(?P<return_type>first|all))?"
            rf"(\s+{index.format(argname='index')})?))"
        ),
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_oov,
    ),
    ("nonascii",): CommandMeta(
        pattern=r"((?P<verb>nonascii) \s+ (?P<target>raw|processed))",
        handler=handle_nonascii,
    ),
    ("look",): CommandMeta(
        pattern=rf"((?P<verb>look) \s+ (?P<target>raw|processed) \s+ ({index.format(argname='index')}|{quoted.format(argname='text')}|{text.format(argname='text')}))",
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_look_unicode,
    ),
    ("play",): CommandMeta(
        pattern=rf"((?P<verb>play) \s+ ({index.format(argname='index')}))",
        convert=partial(
            convert_captures,
            converters={"index": int},
        ),
        handler=handle_play,
    ),
    ("search",): CommandMeta(
        pattern=r"((?P<verb>search) \s+ (?P<query>.*))",
        handler=handle_search,
    ),
    ("filter",): CommandMeta(
        pattern=rf"((?P<verb>fil(ter)?) \s+ {pattern_string.format(argname='pattern')} (\s+ {string.format(argname='target')})?)",
        handler=handle_filter,
    ),
}
