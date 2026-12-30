"""Phonology structs and their model-local command declarations."""

from __future__ import annotations

import re
import unicodedata
from enum import Enum
from typing import TYPE_CHECKING, Annotated, Any, Literal

from attrs import Factory, evolve, field, frozen
from frozendict import frozendict

from kayino.constants import BOS_PLACEHOLDER, EOS_PLACEHOLDER
from kayino.models import CommandMeta, KayinoError, MappingConflictError
from kayino.repl.captures import (
    Capture,
    arguments,
    capture_converters,
    index_regex,
    mapping_pair,
    parse_mapping,
    parse_text,
    pattern_string_regex,
    string_regex,
    word_cap,
    word_or_quoted_regex,
    word_regex,
)
from kayino.repl.render import _all_unicode_points
from kayino.structs.declarations import reference, struct, struct_options
from kayino.structs.query import fetch_struct
from kayino.validators import truthy_value

if TYPE_CHECKING:
    from kayino.project import ProjectState

"""
### Token and pattern structs

Structs for storing individual token strings (each corresponding
to a unique symbol in a pynini.SymbolTable), groups of tokens and
named patterns.
"""


@frozen
class FsaValue:
    """Validate an annotated field against the project's symbol inventory."""


def _token_added(item: Token) -> str:
    """Confirm the inventory surface that was added."""
    return f"Added token {item.string}"


_decode_token = capture_converters(string=parse_text)
_decode_index = capture_converters(index=int)
_index = index_regex.format(argname="index")


@struct_options(
    aliases=(
        "Tok",
        "Token",
    ),
    add=CommandMeta(
        pattern=string_regex.format(argname="string"),
        convert=_decode_token,
        success=_token_added,
    ),
    remove=rf"({word_regex.format(argname='string')}|{_index})",
    convert=_decode_token,
)
@frozen
class Token:
    """An inventory surface form corresponding to one token."""

    string: str = truthy_value
    kind: Literal["token"] = "token"


def _select_pattern_value(
    captures: dict[str, Any],
    state: ProjectState,
) -> tuple[Pattern, dict[str, str]]:
    """Select a pattern by its inventory string for a value update."""
    item = fetch_struct(
        state,
        Pattern,
        "string",
        captures["string"],
    )
    return item, {"value": captures["value"]}


_pattern_name = pattern_string_regex.format(argname="string")
_pattern_value = string_regex.format(argname="value")


@struct_options(
    aliases=(
        "Pat",
        "Pattern",
    ),
    add=(
        "string",
        "value",
    ),
    remove=True,
    convert=_decode_index,
    commands={
        "update": CommandMeta(
            pattern=arguments(
                rf"({_pattern_name}|{_index})",
                _pattern_value,
            ),
            convert=capture_converters(
                value=parse_text,
                index=int,
            ),
            mutation=_select_pattern_value,
        )
    },
)
@frozen
class Pattern:
    """A named expression stored alongside tokens in the symbol inventory."""

    string: Annotated[str, Capture(_pattern_name)] = truthy_value
    value: Annotated[
        str,
        Capture(
            _pattern_value,
            convert=parse_text,
        ),
        FsaValue(),
    ] = truthy_value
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


def _select_rewrite_mapping(
    captures: dict[str, Any],
    state: ProjectState,
) -> tuple[Rewrite, dict[str, str | tuple[str, str]]]:
    """Select a rewrite and prepare an insertion or deletion in its mapping."""
    item = fetch_struct(
        state,
        Rewrite,
        "name",
        captures["name"],
    )
    value = captures["intab"]
    if "outtab" in captures:
        value = (
            value,
            captures["outtab"],
        )
    return item, {"mapping": value}


_name = word_regex.format(argname="name")
_rewrite_mapping = (
    rf"(?P<mapping>({mapping_pair}\s*;\s+)*({mapping_pair};?)?)"
    rf"(\s+L:{string_regex.format(argname='left_context')})?"
    rf"(\s+R:{string_regex.format(argname='right_context')})?"
)
_intab = rf"(?P<intab>{word_or_quoted_regex})"
_outtab = rf"(?P<outtab>{word_or_quoted_regex})"


@struct_options(
    aliases=(
        "rwr",
        "rewrite",
        "Rewrite",
    ),
    add=(
        "name",
        "mapping",
    ),
    remove=True,
    convert=_decode_index,
    commands={
        "append": CommandMeta(
            pattern=arguments(
                _name,
                _intab,
                ">",
                _outtab,
            ),
            mutation=_select_rewrite_mapping,
        ),
        "pop": CommandMeta(
            pattern=arguments(
                _name,
                _intab,
            ),
            mutation=_select_rewrite_mapping,
        ),
    },
    unique="name",
    apply=True,
)
@frozen
class Rewrite:
    """
    A mapping of intab -> outtab strings
    with an optional L/R context.
    """

    name: Annotated[str, word_cap] = truthy_value
    mapping: Annotated[
        frozendict[str, str],
        Capture(
            _rewrite_mapping,
            convert=parse_mapping,
        ),
    ] = field(
        factory=frozendict,
        converter=frozendict,
    )

    left_context: str = ""
    right_context: str = ""


class NoActiveSpecError(KayinoError):
    """Raised when an operation requires an active normalization spec."""


def get_active_spec(state: ProjectState) -> NormalizationSpec | None:
    """Return the selected normalization spec, if one is active."""
    if state.active_spec is None:
        return None
    return fetch_struct(
        state,
        NormalizationSpec,
        "name",
        state.active_spec,
    )


def _select_spec_reference(
    captures: dict[str, str],
    state: ProjectState,
) -> tuple[NormalizationSpec, dict[str, str]]:
    """Select the active spec and prepare a mutation of its chosen reference."""
    item = get_active_spec(state)
    if item is None:
        raise NoActiveSpecError
    field = captures["field"]
    return item, {field: captures["name"] if field == "steps" else captures["string"]}


def _convert_spec_field(captures: dict[str, str]) -> dict[str, str]:
    """Convert a spec command's field aliases to model field names."""
    field = (
        "steps"
        if captures["field"]
        in {
            "step",
            "stp",
        }
        else "licit_patterns"
    )
    return {**captures, "field": field}


def _activate_spec(
    captures: dict[str, str],
    state: ProjectState,
) -> tuple[str, ProjectState]:
    """Set the named normalization spec or display the current selection."""
    if name := captures.get("name"):
        spec = fetch_struct(
            state,
            NormalizationSpec,
            "name",
            name,
        )
        return f"Set active spec to {name}", evolve(
            state,
            active_spec=spec.name,
        )
    spec = get_active_spec(state)
    if spec is None:
        raise NoActiveSpecError
    return f"Current active spec: {spec}", state


_spec_edit = CommandMeta(
    pattern=(
        rf"((?P<field>ste?p)\s+{_name}|"
        rf"(?P<field>pat(tern)?s?|lp)\s+{_pattern_name})"
    ),
    convert=_convert_spec_field,
    mutation=_select_spec_reference,
)


@struct_options(
    aliases=(
        "normspec",
        "spec",
        "NormalizationSpec",
    ),
    add=True,
    remove=True,
    commands={
        "append": _spec_edit,
        "pop": _spec_edit,
        (
            "spec",
            "activate",
        ): CommandMeta(
            pattern=rf"(?P<verb>spec)\s+(?P<subverb>act(ivate)?)(\s+{_name})?",
            handler=_activate_spec,
        ),
    },
    unique="name",
)
@frozen
class NormalizationSpec:
    """
    An ordered list of normalization functions defining a language's textnorm
    pipeline, and an array of patterns whose union defines the set of all
    valid strings for a given language.
    """

    name: str
    steps: Annotated[
        tuple[str, ...],
        reference(
            Rewrite,
            (
                "steps",
                "name",
                "array",
            ),
        ),
    ] = Factory(tuple)
    licit_patterns: Annotated[
        tuple[str, ...],
        reference(
            Pattern,
            (
                "licit_patterns",
                "string",
                "array",
            ),
        ),
    ] = Factory(tuple)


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


def tokens(symbols: tuple[Symbol, ...]) -> tuple[Token, ...]:
    """Return the tokens in their inventory order."""
    return tuple(symbol for symbol in symbols if isinstance(symbol, Token))


def patterns(symbols: tuple[Symbol, ...]) -> tuple[Pattern, ...]:
    """Return the named expressions in their inventory order."""
    return tuple(symbol for symbol in symbols if isinstance(symbol, Pattern))


def _unicode_points(symbol: Symbol) -> str:
    """List the code points of the inventory surface."""
    return _all_unicode_points(symbol.string)


def _unicode_names(symbol: Symbol) -> str:
    """List Unicode character names with a fallback for unnamed values."""
    return " ".join(
        unicodedata.name(
            char,
            "<unnamed>",
        )
        for char in symbol.string
    )


phonology_types = (
    Token,
    Pattern,
    struct(
        Symbol,
        aliases=("Symbol",),
        remove=True,
        convert=capture_converters(
            string=parse_text,
            index=int,
        ),
        unique="string",
        list_columns={
            "unicode_point": _unicode_points,
            "unicode_name": _unicode_names,
        },
    ),
    Rewrite,
    NormalizationSpec,
)
