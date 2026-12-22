"""Assemble the phonology struct definitions."""

from kayino.phonology.structs.cdrewrite_norm import cdrewrite_norm_meta
from kayino.phonology.structs.mapping_norm import mapping_norm_meta
from kayino.phonology.structs.norm_spec import norm_spec_meta
from kayino.phonology.structs.norm_step import norm_step_meta
from kayino.phonology.structs.pattern import pattern_meta
from kayino.phonology.structs.prebuilt_norm import prebuilt_norm_meta
from kayino.phonology.structs.symbol import symbol_meta
from kayino.phonology.structs.token import token_meta

structs = (
    token_meta,
    pattern_meta,
    symbol_meta,
    prebuilt_norm_meta,
    mapping_norm_meta,
    cdrewrite_norm_meta,
    norm_step_meta,
    norm_spec_meta,
)
