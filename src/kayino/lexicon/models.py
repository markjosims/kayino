from typing import Annotated
from uuid import uuid4

from attrs import Factory, frozen
from frozendict import frozendict

from kayino.morphology.models import Feature
from kayino.phonology.models import FsaValue
from kayino.repl.captures import (
    OptionalCapture,
    featnames_cap,
    featvec_cap,
    word_cap,
    word_or_quoted_cap,
    wordlist_cap,
)
from kayino.structs.declarations import reference, struct_options
from kayino.validators import truthy_value


@struct_options(
    aliases=(
        "PartOfSpeech",
        "PoS",
    ),
    add=(
        "name",
        "inflectional_features",
        "lexical_features",
        "principal_parts",
    ),
    remove=True,
    unique="name",
)
@frozen
class PartOfSpeech:
    name: str = truthy_value
    inflectional_features: Annotated[
        tuple[str, ...],
        wordlist_cap,
        OptionalCapture(),
        reference(
            target=Feature,
            feature="name",
        ),
    ] = ()
    lexical_features: Annotated[
        tuple[str, ...],
        featnames_cap,
        OptionalCapture(),
        reference(
            target=Feature,
            feature="name",
        ),
    ] = ()
    principal_parts: Annotated[
        tuple[str, ...],
        wordlist_cap,
    ] = ()


@struct_options(
    aliases=(
        "Word",
        "W",
    ),
    add=(
        "root",
        "part_of_speech",
        "gloss",
    ),
    remove=True,
    unique="name",
)
@frozen
class Word:
    root: str = truthy_value
    part_of_speech: str = truthy_value
    gloss: Annotated[
        str | None,
        word_or_quoted_cap,
    ] = None
    _id: str = Factory(lambda: uuid4().hex)


@struct_options(
    aliases=(
        "WordForm",
        "WF",
    ),
    add=(
        "word_id",
        "inflectional_features",
    ),
    remove=True,
    unique="name",
)
@frozen
class Wordform:
    word_id: Annotated[
        str,
        reference(
            Word,
            (
                "word_id",
                "_id",
                "single",
            ),
        ),
    ] = truthy_value
    inflectional_features: Annotated[
        frozendict[str, str],
        featvec_cap,
    ] = Factory(frozendict)


@struct_options(
    aliases=(
        "WordClass",
        "WC",
    ),
    add=(
        "part_of_speech",
        "pattern",
        "lexical_features",
    ),
    remove=True,
    unique="name",
)
@frozen
class WordClass:
    part_of_speech: Annotated[
        str,
        reference(
            PartOfSpeech,
            (
                "part_of_speech",
                "name",
                "single",
            ),
        ),
    ] = truthy_value
    pattern: Annotated[str | None, word_cap, FsaValue()] = None
    lexical_features: Annotated[
        frozendict[str, str] | None,
        featvec_cap,
        reference(
            PartOfSpeech,
            ("lexical_features", "lexical_features", "subset"),
        ),
    ] = None
