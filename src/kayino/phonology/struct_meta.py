"""Assemble the phonology struct definitions."""

from kayino.phonology.structs.norm_spec import norm_spec_meta
from kayino.phonology.structs.pattern import pattern_meta
from kayino.phonology.structs.rewrite import rewrite_meta
from kayino.phonology.structs.symbol import symbol_meta
from kayino.phonology.structs.token import token_meta

structs = (
    token_meta,
    pattern_meta,
    symbol_meta,
    rewrite_meta,
    norm_spec_meta,
)
