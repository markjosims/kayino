from uuid import uuid4

from attrs import Factory, frozen
from frozendict import frozendict

from kayino.validators import truthy_value


@frozen
class PartOfSpeech:
    name: str = truthy_value
    inflectional_features: tuple[str, ...] = ()
    lexical_features: tuple[str, ...] = ()
    principal_parts: tuple[str, ...] = ()


@frozen
class Word:
    root: str = truthy_value
    part_of_speech: str = truthy_value
    gloss: str | None = None
    _id: str = Factory(lambda: uuid4().hex)


@frozen
class Wordform:
    word_id: str = truthy_value
    inflectional_features: frozendict[str, str] = Factory(frozendict)
