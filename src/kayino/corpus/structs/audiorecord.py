"""Corpus text commands with optional ordinary source provenance."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from kayino.corpus.models import AudioRecord, TextRecord
from kayino.models import CommandMeta, StructMeta
from kayino.repl.captures import convert_captures, floatnum, index, parse_text, text
from kayino.structs.add_hooks import index_to_id, unique_by

if TYPE_CHECKING:
    from kayino.project import ProjectState


def success(item: AudioRecord) -> str:
    """Describe the new record's size."""
    return f"Added audio record with length ({item.end_s - item.start_s} seconds)"


def text_index_to_uuid(
    kwargs: dict[str, Any],
    state: "ProjectState",
) -> dict[str, Any]:

    kwargs["text_id"] = index_to_id(
        state=state,
        index=kwargs.pop("index"),
        foreign_type=TextRecord,
        id_field="_id",
    )
    return kwargs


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
            + floatnum.format(argname="end_s")
            + "s(ec)?"
            + r"(\s+"
            + "text="
            + index.format(argname="index")
            + ")?",
            convert=partial(
                convert_captures,
                converters={
                    "start_s": float,
                    "end_s": float,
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
                "end_s",
            ),
        ),
    ),
)
