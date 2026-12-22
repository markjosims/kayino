from typing import Literal

from attrs import frozen
from frozendict import frozendict

from kayino.validators import nonempty_dict, nonempty_string, nonempty_tuple

"""
### Morphology structs
"""


@frozen
class Feature:
    name: str = nonempty_string
    values: tuple[str, ...] = nonempty_tuple


@frozen
class Stage:
    name: str = nonempty_string
    description: str | None = None


@frozen
class Prefix:
    name: str = nonempty_string
    value: str = nonempty_string
    stage: str = nonempty_string
    kind: Literal["prefix"] = "prefix"


@frozen
class Suffix:
    name: str = nonempty_string
    value: str = nonempty_string
    stage: str = nonempty_string
    kind: Literal["suffix"] = "suffix"


@frozen
class Suppletion:
    name: str = nonempty_string
    value: str = nonempty_string
    stage: str = nonempty_string
    kind: Literal["suppletion"] = "suppletion"


@frozen
class PrincipalPart:
    name: str = nonempty_string
    value: str = nonempty_string
    stage: Literal["principal_part_selection"] = "principal_part_selection"
    kind: Literal["principal_part"] = "principal_part"


@frozen
class Replace:
    name: str = nonempty_string
    value: frozendict[str, str] = nonempty_dict
    stage: str = nonempty_string
    kind: Literal["replace"] = "replace"


type MarkerStep = Prefix | Suffix | Replace | PrincipalPart | Suppletion


@frozen
class FeatureMarker:
    name: str = nonempty_string
    marker_names: tuple[str, ...] = nonempty_tuple
    feature_name: str = nonempty_string
    feature_value: str = nonempty_string


@frozen
class MultiFeatureMarker:
    name: str = nonempty_string
    marker_names: tuple[str, ...] = nonempty_tuple
    feature_values: frozendict[str, str] = nonempty_dict


@frozen
class FeatureMarkerSet:
    name: str = nonempty_string
    feature_markers: tuple[str, ...] = nonempty_tuple


@frozen
class MultiFeatureMarkerSet:
    name: str = nonempty_string
    feature_markers: tuple[str, ...] = nonempty_tuple


@frozen
class Morphology:
    feature: tuple[Feature, ...] = ()
    markerstep: tuple[MarkerStep, ...] = ()

    featuremarker: tuple[FeatureMarker, ...] = ()
    multifeaturemarker: tuple[MultiFeatureMarker, ...] = ()

    featuremarkerset: tuple[FeatureMarkerSet, ...] = ()
    multifeaturemarkerset: tuple[MultiFeatureMarkerSet, ...] = ()
