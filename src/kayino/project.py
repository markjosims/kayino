import json
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from attrs import Factory, asdict, frozen
from cattrs import structure
from frozendict import frozendict
from prompt_toolkit.formatted_text import FormattedText

from kayino.asr.commands import commands as asr_commands
from kayino.corpus.commands import commands as corpus_commands
from kayino.corpus.models import Corpus
from kayino.corpus.struct_meta import structs as corpus_structs
from kayino.models import (
    CommandMeta,
    StateLoadError,
    StateSaveError,
    StructMeta,
    StructType,
)
from kayino.morphology.models import Morphology
from kayino.morphology.struct_meta import structs as morphology_structs
from kayino.phonology.commands import commands as phonology_commands
from kayino.phonology.models import Phonology
from kayino.phonology.prebuilt import PREBUILT_NORMS
from kayino.phonology.struct_meta import structs as phonology_structs

structs = (
    *phonology_structs,
    *corpus_structs,
    *morphology_structs,
)
by_type = frozendict({meta.model: meta for meta in structs})


def init_phonology() -> Phonology:
    """Seed phonology with the bundled normalization steps."""
    return Phonology(normstep=tuple(PREBUILT_NORMS.values()))


@frozen
class ProjectState:
    """Persist project data while sharing struct metadata across instances."""

    struct_metadata: ClassVar[Mapping[StructType, StructMeta]] = by_type
    phonology: Phonology = Factory(init_phonology)
    corpus: Corpus = Factory(Corpus)
    morphology: Morphology = Factory(Morphology)
    active_spec: str | None = None


def handle_save(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Serialize the entire project as a JSON file."""
    path = kwargs["path"]
    try:
        Path(path).with_suffix(".json").write_text(
            json.dumps(
                asdict(state),
                indent=2,
                ensure_ascii=True,
            )
        )
    except Exception as e:
        raise StateSaveError(f"{path}: {e}") from e

    return f"Saved to {path}!", state


def handle_load(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Read a project in the current JSON format."""
    path = kwargs["path"]
    try:
        state_data = json.loads(Path(path).with_suffix(".json").read_bytes())
        state = structure(
            state_data,
            ProjectState,
        )
    except Exception as e:
        raise StateLoadError(f"{path}: {e}") from e
    return f"Loaded {path}!", state


project_commands = {
    ("save",): CommandMeta(
        pattern=r"((?P<verb>save) \s+(?P<path>.*))",
        handler=handle_save,
    ),
    ("load",): CommandMeta(
        pattern=r"((?P<verb>load) \s+(?P<path>.*))",
        handler=handle_load,
    ),
}

commands = {
    **phonology_commands,
    **corpus_commands,
    **project_commands,
    **asr_commands,
}
