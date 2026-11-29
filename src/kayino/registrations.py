"""Compose the metadata exported by each domain."""

from frozendict import frozendict

from kayino.corpus.hooks import structs as corpus_structs
from kayino.phonology.hooks import structs as phonology_structs

structs = (*phonology_structs, *corpus_structs)
by_type = frozendict((meta.model, meta) for meta in structs)
