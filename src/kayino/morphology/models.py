from enum import Enum
from typing import Literal

from attrs import frozen
from frozendict import frozendict

"""
### Morphology structs
"""


@frozen
class Feature:
    name: str
    values: tuple[str, ...]


@frozen
class Stage:
    name: str
    description: str | None = None


@frozen
class PrefixMarker:
    kind: Literal["prefix"] = "prefix"
    name: str
    value: str
    stage: str


@frozen
class SuffixMarker:
    kind: Literal["suffix"] = "suffix"
    name: str
    value: str
    stage: str


@frozen
class SuppletionMarker:
    kind: Literal["suppletion"] = "suppletion"
    name: str
    value: str
    stage: str


@frozen
class PrincipalPartMarker:
    kind: Literal["principal_part"] = "principal_part"
    name: str
    value: str
    stage: Literal["principal_part_selection"] = "principal_part_selection"


@frozen
class ReplaceMarker:
    kind: Literal["replace"] = "replace"
    name: str
    value: tuple[str, str]
    stage: str


@frozen
class FeatureMarker:
    name: str
    marker_names: tuple[str, ...]
    feature_name: str
    feature_value: str


@frozen
class MultiFeatureMarker:
    name: str
    marker_names: tuple[str, ...]
    feature_values: frozendict[str, str]


@frozen
class FeatureMarkerSet:
    name: str
    feature_markers: tuple[str, ...]


@frozen
class MultiFeatureMarkerSet:
    name: str
    feature_markers: tuple[str, ...]


# need to integrate boundary symbols -, = with symbol table
# also [feature=value] symbols
# maybe add `SystemToken` struct + hooks for auto construction?
