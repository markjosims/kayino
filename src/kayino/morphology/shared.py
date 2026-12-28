import re

from kayino.models import FeatvecConfictError
from kayino.repl.captures import featval_cap


def parse_featvec(text: str) -> dict[str, str]:
    featvec = {}
    for feature, value in re.findall(
        featval_cap,
        text,
    ):
        if feature in featvec:
            raise FeatvecConfictError(f"Duplicate feature: {feature}")
        featvec[feature] = value
    return featvec


def parse_featnames(text: str) -> tuple[str, ...]:
    return text.split(",")


def stringify_feature_vec(
    feature_name: str | None = None,
    feature_value: str | None = None,
    feature_vec: dict[str, str] | None = None,
) -> str:
    if feature_vec is None:
        if type(feature_name) is not str or type(feature_value) is not str:
            raise TypeError(
                "`feature_name` and `feature_value` must be str if `feature_vec` is None "
                f"but got {type(feature_name)=} and {type(feature_value)=}"
            )
        feature_vec = {feature_name: feature_value}
    elif feature_name is not None or feature_value is not None:
        raise TypeError(
            "`featur_name` and `feature_value` must be None if `feature_vec` is not None,"
            f"but got {feature_name=} and {feature_value=}"
        )
    feature_str = "<:"
    for key in sorted(feature_vec.keys()):
        value = feature_vec[key]
        feature_str += f"{key}={value}"
    feature_str += ":>"

    return feature_str
