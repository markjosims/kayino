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


@frozen
class FeatureValue:
    feature: str = truthy_value
    name: str = truthy_value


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
class Rule:
    name: str = truthy_value
    value: tuple[str, ...] = truthy_value
    stage: str = truthy_value
    kind: Literal["rule"] = "rule"


type MarkerStep = Prefix | Suffix | Rule | PrincipalPart | Suppletion


@frozen
class SimpleFeatureMarker:
    name: str = truthy_value
    marker_names: tuple[str, ...] = truthy_value
    feature_name: str = truthy_value
    feature_value: str = truthy_value
    kind: Literal["simple"] = "simple"


@frozen
class MultiFeatureMarker:
    name: str = truthy_value
    marker_names: tuple[str, ...] = truthy_value
    feature_values: frozendict[str, str] = truthy_value
    kind: Literal["multi"] = "multi"


type FeatureMarker = SimpleFeatureMarker | MultiFeatureMarker


@frozen
class SimpleFeatureMarkerSet:
    name: str = truthy_value
    feature: str = truthy_value
    feature_markers: tuple[str, ...] = truthy_value


@frozen
class MultiFeatureMarkerSet:
    name: str = truthy_value
    features: tuple[str, ...] = truthy_value
    feature_markers: tuple[str, ...] = truthy_value


@frozen
class Morphology:
    feature: tuple[Feature, ...] = ()
    featurevalue: tuple[FeatureValue, ...] = ()
    stage: tuple[Stage, ...] = ()

    markerstep: tuple[MarkerStep, ...] = ()
    featuremarker: tuple[FeatureMarker, ...] = ()

    simplefeaturemarkerset: tuple[SimpleFeatureMarkerSet, ...] = ()
    multifeaturemarkerset: tuple[MultiFeatureMarkerSet, ...] = ()
