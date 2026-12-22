from enum import Enum
from typing import Literal

from attrs import Factory, field, frozen
from frozendict import frozendict

from kayino.validators import nonempty_string

"""
### Token and pattern structs

Structs for storing individual token strings (each corresponding
to a unique symbol in a pynini.SymbolTable), groups of tokens and
named patterns.
"""


@frozen
class Token:
    """An inventory surface form corresponding to one token."""

    string: str = nonempty_string
    kind: Literal["token"] = "token"


@frozen
class Pattern:
    """A named expression stored alongside tokens in the symbol inventory."""

    string: str = nonempty_string
    value: str = nonempty_string
    kind: Literal["pattern"] = "pattern"


@frozen
class OovToken:
    string: str = nonempty_string
    kind: Literal["oov"] = "oov"


@frozen
class Operator:
    string: str = nonempty_string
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
class PrebuiltNorm:
    """
    Pre-written functions defined in kayino/prebuilt.py.
    The struct only stores the function name and a human-friendly
    description.
    """

    name: str = nonempty_string
    description: str = ""
    kind: Literal["prebuilt"] = "prebuilt"


@frozen
class MappingNorm:
    """
    A mapping of intab -> outtab strings.
    """

    name: str = nonempty_string
    data: frozendict[str, str] = field(
        factory=frozendict,
        converter=frozendict,
    )
    description: str = ""
    kind: Literal["mapping"] = "mapping"


@frozen
class CdrewriteArgs:
    """
    Input arguments for pynini.cdrewrite.
    """

    input_str: str = ""
    output_str: str = ""
    left_context: str = ""
    right_context: str = ""


@frozen
class CdrewriteNorm:
    """
    A contextual rewrite rule.
    """

    data: CdrewriteArgs
    name: str = nonempty_string
    description: str = ""
    kind: Literal["cdrewrite"] = "cdrewrite"


# Union of all norm types
type NormStep = PrebuiltNorm | MappingNorm | CdrewriteNorm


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
    status: NormalizationStatus = "unknown"
    word: str = nonempty_string
    payload: tuple[str, ...] | None = None


@frozen
class Phonology:
    """Ordered symbol and normalization collections for a project."""

    symbol: tuple[Symbol, ...] = ()
    normstep: tuple[NormStep, ...] = ()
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
