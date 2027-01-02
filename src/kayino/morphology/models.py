"""Frozen morphology structs and their project declarations."""

from typing import Annotated, Literal

from attrs import frozen
from frozendict import frozendict

from kayino.lexicon.models import PartOfSpeech
from kayino.morphology.shared_models import Feature, FeatureValue
from kayino.phonology.models import FsaValue, Rewrite
from kayino.repl.captures import (
    Capture,
    capture_converters,
    featnames_cap,
    featval_arg,
    featvec_cap,
    word_cap,
    word_regex,
    wordlist_cap,
)
from kayino.structs.declarations import reference, struct, struct_options
from kayino.validators import truthy_value

_index = capture_converters(index=int)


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


_stage = Capture("stage:" + word_regex)
_marker_args = (
    "name",
    "value",
    "stage",
)
MarkerValue = Annotated[str, word_cap, FsaValue()]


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

    name: Annotated[str, word_cap] = truthy_value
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

    name: Annotated[str, word_cap] = truthy_value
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

    name: Annotated[str, word_cap] = truthy_value
    value: MarkerValue = truthy_value
    stage: Annotated[str, _stage] = truthy_value
    kind: Literal["suppletion"] = "suppletion"


@struct_options(
    aliases=(
        "Rule",
        "rule",
    ),
    add=("name", "value"),
    remove=True,
    convert=_index,
)
@frozen
class PrincipalPart:
    """Select a named principal part when compiling a paradigm."""

    name: Annotated[str, word_cap] = truthy_value
    value: Annotated[
        str,
        word_cap,
        reference(
            PartOfSpeech,
            "principal_parts",
            one_or_more=True,
            subset=True,
        ),
    ] = truthy_value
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

    name: Annotated[str, word_cap] = truthy_value
    value: Annotated[
        tuple[str, ...],
        wordlist_cap,
        reference(
            Rewrite,
            "name",
            each=True,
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

    name: Annotated[str, word_cap] = truthy_value
    marker_names: Annotated[
        tuple[str, ...],
        wordlist_cap,
        reference(
            MarkerStep,
            "name",
            each=True,
        ),
    ] = truthy_value
    feature_name: Annotated[
        str,
        Capture(featval_arg),
        reference(
            Feature,
            "name",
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

    name: Annotated[str, word_cap] = truthy_value
    marker_names: Annotated[
        tuple[str, ...],
        wordlist_cap,
        reference(
            MarkerStep,
            "name",
            each=True,
        ),
    ] = truthy_value
    feature_values: Annotated[
        frozendict[str, str],
        featvec_cap,
        reference(
            Feature,
            "name",
            each=True,
        ),
        reference(
            FeatureValue,
            key="feature",
            value="name",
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

    name: Annotated[str, word_cap] = truthy_value
    feature: Annotated[str, word_cap] = truthy_value
    feature_markers: Annotated[
        tuple[str, ...],
        wordlist_cap,
        reference(
            SimpleFeatureMarker,
            "name",
            each=True,
            where={"feature": "feature_name"},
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

    name: Annotated[str, word_cap] = truthy_value
    features: Annotated[
        tuple[str, ...],
        featnames_cap,
    ] = truthy_value
    feature_markers: Annotated[
        tuple[str, ...],
        wordlist_cap,
        reference(
            MultiFeatureMarker,
            "name",
            each=True,
            where={"features": "feature_values"},
        ),
    ] = truthy_value


type FeatureMarkerSet = SimpleFeatureMarkerSet | MultiFeatureMarkerSet

markerset_options = struct(
    FeatureMarkerSet,
    aliases=(
        "FeatureMarkerSet",
        "MarkerSet",
        "FMS",
        "MS",
    ),
    apply=True,
    unique="name",
)

morphology_types = (
    Feature,
    marker_step_options,
    Stage,
    Prefix,
    Suffix,
    Suppletion,
    Rule,
    PrincipalPart,
    FeatureValue,
    markerset_options,
    feature_marker_options,
)
