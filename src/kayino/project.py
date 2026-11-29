from collections.abc import Mapping
from typing import ClassVar

from attrs import Factory, frozen

from kayino.corpus.models import Corpus
from kayino.models import StructMeta, StructType
from kayino.phonology.models import Phonology
from kayino.phonology.prebuilt import PREBUILT_NORMS
from kayino.registrations import by_type


def init_phonology() -> Phonology:
    """Seed phonology with the bundled normalization steps."""
    return Phonology(normstep=tuple(PREBUILT_NORMS.values()))


@frozen
class ProjectState:
    """Project registries and interactive selection, serialized together."""

    struct_metadata: ClassVar[Mapping[StructType, StructMeta]] = by_type

    phonology: Phonology = Factory(init_phonology)
    corpus: Corpus = Factory(Corpus)
    active_spec: str | None = None
