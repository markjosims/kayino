"""Composition of the currently enabled domain struct registrations."""

from kayino.corpus.hooks import structs as corpus_structs
from kayino.phonology.hooks import structs as phonology_structs, registry_checks

structs = (*phonology_structs, *corpus_structs)
