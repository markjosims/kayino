"""
Reusable attrs validator functions. Unlike from hooks in `structs/item_checks.py`
which require access to the Kayino `ProjectState`, these scope only to the internal
data passed to a single struct and are handled by the `(c)attrs` structure lifecycle.
"""

from attrs import field
from frozendict import frozendict


def is_truthy(self, attribute, value):
    if not value:
        raise ValueError(
            f"Attribute {attribute} must be truthy for {self}, got {value}"
        )


# Defining as named field as "truthy string/tuple" are common field types
# across Kayino structs
nonempty_string = field(
    type=str,
    validator=is_truthy,
)
nonempty_tuple = field(
    type=tuple,
    validator=is_truthy,
)
nonempty_dict = field(
    type=frozendict,
    validator=is_truthy,
)
