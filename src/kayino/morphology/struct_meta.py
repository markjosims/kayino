from kayino.morphology.structs.affix_suppletion_markers import (
    prefix_meta,
    suffix_meta,
    suppletion_meta,
)
from kayino.morphology.structs.feature import feature_meta
from kayino.morphology.structs.feature_markers import (
    featuremarker_meta,
    multifeaturemarker_meta,
    simplefeaturemarker_meta,
)
from kayino.morphology.structs.feature_value import featurevalue_meta
from kayino.morphology.structs.marker_step import markerstep_meta
from kayino.morphology.structs.mfm_set import mfmset_meta
from kayino.morphology.structs.rule import rule_meta
from kayino.morphology.structs.sfm_set import sfmset_meta
from kayino.morphology.structs.stage import stage_meta

structs = (
    feature_meta,
    markerstep_meta,
    stage_meta,
    prefix_meta,
    suffix_meta,
    suppletion_meta,
    rule_meta,
    featurevalue_meta,
    featuremarker_meta,
    multifeaturemarker_meta,
    simplefeaturemarker_meta,
    sfmset_meta,
    mfmset_meta,
)
