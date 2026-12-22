from typing import Literal

from attrs import frozen
from frozendict import frozendict

from kayino.validators import truthy_value

"""
### Morphology structs
"""


@frozen
class Feature:
    name: str = truthy_value
    values: tuple[str, ...] = truthy_value


@frozen
class Stage:
    name: str = truthy_value
    description: str | None = None


@frozen
class Prefix:
    name: str = truthy_value
    value: str = truthy_value
    stage: str = truthy_value
    kind: Literal["prefix"] = "prefix"


@frozen
class Suffix:
    name: str = truthy_value
    value: str = truthy_value
    stage: str = truthy_value
    kind: Literal["suffix"] = "suffix"


@frozen
class Suppletion:
    name: str = truthy_value
    value: str = truthy_value
    stage: str = truthy_value
    kind: Literal["suppletion"] = "suppletion"


@frozen
class PrincipalPart:
    name: str = truthy_value
    value: str = truthy_value
    stage: Literal["principal_part_selection"] = "principal_part_selection"
    kind: Literal["principal_part"] = "principal_part"


@frozen
class Map:
    name: str = truthy_value
    value: frozendict[str, str] = truthy_value
    stage: str = truthy_value
    kind: Literal["map"] = "map"


type MarkerStep = Prefix | Suffix | Map | PrincipalPart | Suppletion


@frozen
class FeatureMarker:
    name: str = truthy_value
    marker_names: tuple[str, ...] = truthy_value
    feature_name: str = truthy_value
    feature_value: str = truthy_value


@frozen
class MultiFeatureMarker:
    name: str = truthy_value
    marker_names: tuple[str, ...] = truthy_value
    feature_values: frozendict[str, str] = truthy_value


@frozen
class FeatureMarkerSet:
    name: str = truthy_value
    feature_markers: tuple[str, ...] = truthy_value


@frozen
class MultiFeatureMarkerSet:
    name: str = truthy_value
    feature_markers: tuple[str, ...] = truthy_value


@frozen
class Morphology:
    feature: tuple[Feature, ...] = ()
    stage: tuple[Stage, ...] = ()

    markerstep: tuple[MarkerStep, ...] = ()
    featuremarker: tuple[FeatureMarker, ...] = ()
    multifeaturemarker: tuple[MultiFeatureMarker, ...] = ()

    featuremarkerset: tuple[FeatureMarkerSet, ...] = ()
    multifeaturemarkerset: tuple[MultiFeatureMarkerSet, ...] = ()
