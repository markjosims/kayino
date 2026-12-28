from enum import Enum
from typing import Literal

from attrs import Factory, field, frozen
from frozendict import frozendict

from kayino.constants import BOS_PLACEHOLDER, EOS_PLACEHOLDER
from kayino.validators import truthy_value

"""
### Token and pattern structs

Structs for storing individual token strings (each corresponding
to a unique symbol in a pynini.SymbolTable), groups of tokens and
named patterns.
"""


@frozen
class Token:
    """An inventory surface form corresponding to one token."""

    string: str = truthy_value
    kind: Literal["token"] = "token"


@frozen
class Pattern:
    """A named expression stored alongside tokens in the symbol inventory."""

    string: str = truthy_value
    value: str = truthy_value
    kind: Literal["pattern"] = "pattern"


@frozen
class OovToken:
    string: str = truthy_value
    kind: Literal["oov"] = "oov"


@frozen
class Operator:
    string: str = truthy_value
    kind: Literal["operator"] = "operator"


type Symbol = Token | Pattern
type TokenLike = Token | Pattern | OovToken | Operator

"""
### Norm

A function that maps a string to a normalized output string.
The struct data itself must be JSON serializable, so each
type of norm function defines the data fields needed to interpret
the function.
"""


@frozen
class Rewrite:
    """
    A mapping of intab -> outtab strings
    with an optional L/R context.
    """

    name: str = truthy_value
    mapping: frozendict[str, str] = field(
        factory=frozendict,
        converter=frozendict,
    )

    left_context: str = ""
    right_context: str = ""


@frozen
class NormalizationSpec:
    """
    An ordered list of normalization functions defining a language's textnorm
    pipeline, and an array of patterns whose union defines the set of all
    valid strings for a given language.
    """

    name: str
    steps: tuple[str, ...] = Factory(tuple)
    licit_patterns: tuple[str, ...] = Factory(tuple)


# Status indicating whether a string conforms to the constraints
# defined by a normalization spec
NormalizationStatus = Literal[
    "unknown",
    "licit",
    "illicit_token",
    "illicit_pattern",
    "compilation_error",
]


@frozen
class NormalizedWord:
    word: str = truthy_value
    status: NormalizationStatus = "unknown"
    payload: tuple[str, ...] | None = None


@frozen
class Phonology:
    """Ordered symbol and normalization collections for a project."""

    symbol: tuple[Symbol, ...] = ()
    rewrite: tuple[Rewrite, ...] = ()
    normalizationspec: tuple[NormalizationSpec, ...] = ()


"""
## Regex symbols

Enumeration over regex symbols for purposes of compiling FSAs
from pattern strings.
"""


class RegexSymbols(Enum):
    STAR = Operator(string="*")
    PLUS = Operator(string="+")
    OPTIONAL = Operator(string="?")
    UNION = Operator(string="|")
    ALPHABET_NEGATION = Operator(string="^")
    CHAR_NEGATION = Operator(string="~")
    LEFT_PAREN = Operator(string="(")
    RIGHT_PAREN = Operator(string=")")
    LEFT_BRACKET = Operator(string="[")
    RIGHT_BRACKET = Operator(string="]")
    DOT = Operator(string=".")
    BOS = Operator(string=BOS_PLACEHOLDER)
    EOS = Operator(string=EOS_PLACEHOLDER)


LEFT_DELIMITERS = (
    RegexSymbols.LEFT_BRACKET.value,
    RegexSymbols.LEFT_PAREN.value,
)
RIGHT_DELIMITERS = (
    RegexSymbols.RIGHT_BRACKET.value,
    RegexSymbols.RIGHT_PAREN.value,
)
UNARY_OPERATORS = (
    RegexSymbols.STAR.value,
    RegexSymbols.PLUS.value,
    RegexSymbols.OPTIONAL.value,
)
NEGATION_OPERATORS = (
    RegexSymbols.ALPHABET_NEGATION.value,
    RegexSymbols.CHAR_NEGATION.value,
)

STRING_TO_OPERATOR: dict[str, Operator] = {}
for member in RegexSymbols:
    STRING_TO_OPERATOR[member.value.string] = member.value


"""
### Phonology query helpers
"""


def tokens(phonology: Phonology) -> tuple[Token, ...]:
    symbols = phonology.symbol
    tokens = [symbol for symbol in symbols if isinstance(symbol, Token)]
    return tokens


def patterns(phonology: Phonology) -> tuple[Token, ...]:
    symbols = phonology.symbol
    patterns = [symbol for symbol in symbols if isinstance(symbol, Pattern)]
    return patterns
