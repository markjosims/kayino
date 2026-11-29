"""Bundled normalization steps, seeded automatically for new projects."""

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import PrebuiltNorm
from kayino.repl.captures import _name_word

prebuilt_norm_meta = StructMeta(
    model=PrebuiltNorm,
    aliases=("PrebuiltNorm",),
    commands={
        ("list",): CommandMeta(),
        ("remove",): CommandMeta(pattern=_name_word),
    },
)
