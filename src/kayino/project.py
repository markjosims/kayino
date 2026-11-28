from attrs import Factory, frozen
from kayino.corpus.models import Corpus, Text
from kayino.models import Registry
from kayino.structs import init_registry

@frozen
class ProjectState:
    """Project registries and interactive selection, serialized together."""
    registry: Registry = Factory(init_registry)
    corpus: Corpus = Factory(Corpus)
    active_spec: str | None = None

    @property
    def texts(self) -> tuple[Text, ...]:
        """Expose corpus texts in insertion order to existing REPL commands."""
        return self.corpus.Text
