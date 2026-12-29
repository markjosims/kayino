"""Frozen morphology structs and their project declarations."""

from typing import Annotated, Literal

from attrs import frozen
from frozendict import frozendict

from kayino.morphology.shared import parse_featnames, parse_featvec
from kayino.phonology.models import FsaValue, Rewrite
from kayino.repl.captures import (
    capture_converters,
    featnames_cap,
    featval_arg,
    featvec_cap,
    word_cap,
    wordlist_cap,
)
from kayino.structs.declarations import Capture, reference, struct, struct_options
from kayino.validators import truthy_value

_index = capture_converters(index=int)
_word = Capture(word_cap)
_word_list = Capture(
    wordlist_cap,
    convert=str.split,
)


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
        _word,
        reference(
            Feature,
            feature="name",
        ),
    ] = truthy_value
    name: Annotated[str, _word] = truthy_value


@struct_options(
    aliases=(
        "stage",
        "Stage",
    ),
    add=True,
    remove=True,
    convert=_index,
    unique="name",
)
@frozen
class Stage:
    """A named position in the project-wide marker application order."""

    name: str = truthy_value
    description: str | None = None


_stage = Capture("stage:" + word_cap)
_marker_args = (
    "name",
    "value",
    "stage",
)
MarkerValue = Annotated[str, _word, FsaValue()]


@struct_options(
    aliases=(
        "Prefix",
        "Pre",
    ),
    add=_marker_args,
    remove=True,
    convert=_index,
)
@frozen
class Prefix:
    """A marker that prepends its compiled value."""

    name: Annotated[str, _word] = truthy_value
    value: MarkerValue = truthy_value
    stage: Annotated[str, _stage] = truthy_value
    kind: Literal["prefix"] = "prefix"


@struct_options(
    aliases=(
        "Suffix",
        "Suff",
        "Suf",
    ),
    add=_marker_args,
    remove=True,
    convert=_index,
)
@frozen
class Suffix:
    """A marker that appends its compiled value."""

    name: Annotated[str, _word] = truthy_value
    value: MarkerValue = truthy_value
    stage: Annotated[str, _stage] = truthy_value
    kind: Literal["suffix"] = "suffix"


@struct_options(
    aliases=(
        "Suppletion",
        "Supp",
    ),
    add=_marker_args,
    remove=True,
    convert=_index,
)
@frozen
class Suppletion:
    """A marker that replaces the entire input with its value."""

    name: Annotated[str, _word] = truthy_value
    value: MarkerValue = truthy_value
    stage: Annotated[str, _stage] = truthy_value
    kind: Literal["suppletion"] = "suppletion"


@frozen
class PrincipalPart:
    name: str = truthy_value
    value: str = truthy_value
    stage: Literal["principal_part_selection"] = "principal_part_selection"
    kind: Literal["principal_part"] = "principal_part"


@struct_options(
    aliases=(
        "Rule",
        "rule",
    ),
    add=_marker_args,
    remove=True,
    convert=_index,
)
@frozen
class Rule:
    """An ordered sequence of project rewrites applied at one stage."""

    name: Annotated[str, _word] = truthy_value
    value: Annotated[
        tuple[str, ...],
        _word_list,
        reference(
            Rewrite,
            (
                "value",
                "name",
                "array",
            ),
        ),
    ] = truthy_value
    stage: Annotated[str, _stage] = truthy_value
    kind: Literal["rule"] = "rule"


type MarkerStep = Prefix | Suffix | Rule | PrincipalPart | Suppletion

marker_step_options = struct(
    MarkerStep,
    aliases=(
        "Mstep",
        "MarkerStep",
    ),
    remove=True,
    apply=True,
    convert=_index,
    unique="name",
    item_checks=(
        reference(
            Stage,
            stage="name",
        ),
    ),
)


@struct_options(
    aliases=(
        "SimpleFeatureMarker",
        "SimpleFeatMarker",
        "SFM",
    ),
    add=(
        "name",
        "feature_name",
        "marker_names",
    ),
    remove=True,
    convert=_index,
    item_checks=(
        reference(
            FeatureValue,
            feature_value="name",
            feature_name="feature",
        ),
    ),
)
@frozen
class SimpleFeatureMarker:
    """Mark one feature value using an ordered sequence of steps."""

    name: Annotated[str, _word] = truthy_value
    marker_names: Annotated[tuple[str, ...], _word_list] = truthy_value
    feature_name: Annotated[
        str,
        Capture(featval_arg),
        reference(
            Feature,
            feature_name="name",
        ),
    ] = truthy_value
    feature_value: str = truthy_value
    kind: Literal["simple"] = "simple"


@struct_options(
    aliases=(
        "MultiFeatureMarker",
        "MultiFeatMarker",
        "MFM",
    ),
    add=(
        "name",
        "feature_values",
        "marker_names",
    ),
    remove=True,
    convert=_index,
)
@frozen
class MultiFeatureMarker:
    """Mark a feature vector using an ordered sequence of steps."""

    name: Annotated[str, _word] = truthy_value
    marker_names: Annotated[tuple[str, ...], _word_list] = truthy_value
    feature_values: Annotated[
        frozendict[str, str],
        Capture(
            featvec_cap,
            convert=parse_featvec,
        ),
        reference(
            Feature,
            (
                "feature_values",
                "name",
                "array",
            ),
        ),
        reference(
            FeatureValue,
            (
                "feature_values",
                (
                    "feature",
                    "name",
                ),
                "map",
            ),
        ),
    ] = truthy_value
    kind: Literal["multi"] = "multi"


type FeatureMarker = SimpleFeatureMarker | MultiFeatureMarker

feature_marker_options = struct(
    FeatureMarker,
    aliases=(
        "FeatureMarker",
        "FeatMarker",
        "FeatMark",
        "FM",
    ),
    apply=True,
    unique="name",
    item_checks=(
        reference(
            MarkerStep,
            (
                "marker_names",
                "name",
                "array",
            ),
        ),
    ),
)


@struct_options(
    aliases=(
        "SimpleFeatureMarkerSet",
        "SFMSet",
        "SFMS",
    ),
    add=(
        "name",
        "feature",
        "feature_markers",
    ),
    remove=True,
    apply=True,
    convert=_index,
    unique="name",
)
@frozen
class SimpleFeatureMarkerSet:
    """Collect the markers for the values of a single feature."""

    name: Annotated[str, _word] = truthy_value
    feature: Annotated[str, _word] = truthy_value
    feature_markers: Annotated[
        tuple[str, ...],
        _word_list,
        reference(
            SimpleFeatureMarker,
            (
                "feature_markers",
                (
                    "name",
                    frozendict({"feature": "feature_name"}),
                ),
                "array",
            ),
        ),
    ] = truthy_value


@struct_options(
    aliases=(
        "MultiFeatureMarkerSet",
        "MFMSet",
        "MFMS",
    ),
    add=(
        "name",
        "features",
        "feature_markers",
    ),
    remove=True,
    apply=True,
    convert=_index,
    unique="name",
)
@frozen
class MultiFeatureMarkerSet:
    """Collect markers that share the same feature names."""

    name: Annotated[str, _word] = truthy_value
    features: Annotated[
        tuple[str, ...],
        Capture(
            featnames_cap,
            convert=parse_featnames,
        ),
    ] = truthy_value
    feature_markers: Annotated[
        tuple[str, ...],
        _word_list,
        reference(
            MultiFeatureMarker,
            (
                "feature_markers",
                (
                    "name",
                    frozendict({"features": "feature_values"}),
                ),
                "array",
            ),
        ),
    ] = truthy_value


morphology_types = (
    Feature,
    marker_step_options,
    Stage,
    Prefix,
    Suffix,
    Suppletion,
    Rule,
    FeatureValue,
    feature_marker_options,
    MultiFeatureMarker,
    SimpleFeatureMarker,
    SimpleFeatureMarkerSet,
    MultiFeatureMarkerSet,
)
