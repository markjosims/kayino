from functools import partial

from kayino.structs.names import structname
from kayino.models import Symbol
from kayino.phonology.models import NormStep, Phonology
from kayino.phonology.prebuilt import PREBUILT_NORMS
from kayino.phonology.structs.token import token_meta
from kayino.structs.add_hooks import unique_by

structs = (token_meta,)
registry_checks = {
    Symbol: (
    ,
    )
}


def init_phonology() -> Phonology:
    data = {}
    prebuilt = tuple(PREBUILT_NORMS.values())
    data[structname(NormStep)] = prebuilt
    phonology = Phonology(**data)
    return phonology
