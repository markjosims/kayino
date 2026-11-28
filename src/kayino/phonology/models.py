from typing import Literal
from attrs import frozen

@frozen
class Token:
    """An inventory surface corresponding to one token."""
    string: str
    kind: Literal['token'] = 'token'

@frozen
class Pattern:
    """A named expression stored alongside tokens in the symbol inventory."""
    string: str
    value: str
    kind: Literal['pattern'] = 'pattern'

type Symbol = Token | Pattern
