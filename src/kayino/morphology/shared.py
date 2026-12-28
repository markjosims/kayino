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
