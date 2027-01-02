"""
Feature and FeatureValue are kept in a separate module from
`models.py` to avoid cycle errors between PrincipalPartMarker
and PartOfSpeech.
"""

from typing import Annotated

from attrs import frozen

from kayino.repl.captures import capture_converters, word_cap
from kayino.structs.declarations import reference, struct_options
from kayino.validators import truthy_value

_index = capture_converters(index=int)


@struct_options(
    aliases=(
        "Feat",
        "Feature",
    ),
    add=True,
    remove=True,
    convert=_index,
    unique="name",
)
@frozen
class Feature:
    """A named grammatical feature."""

    name: str = truthy_value


@struct_options(
    aliases=(
        "FeatureValue",
        "FeatVal",
        "FV",
    ),
    add=(
        "feature",
        "name",
    ),
    remove=(
        "feature",
        "name",
    ),
    unique=(
        "feature",
        "name",
    ),
)
@frozen
class FeatureValue:
    """A named value within a grammatical feature."""

    feature: Annotated[
        str,
        word_cap,
        reference(
            Feature,
            "name",
        ),
    ] = truthy_value
    name: Annotated[str, word_cap] = truthy_value
