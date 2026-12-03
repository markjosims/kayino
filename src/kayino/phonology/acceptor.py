"""
Compiles inventory + features into a pynini SymbolTable, builds a token map
for pattern string tokenization, and compiles all patterns into pynini FSAs
via recursive descent parsing.
"""

from __future__ import annotations

import enum
import re
from array import array
from collections import defaultdict
from collections.abc import Callable, Sequence
from functools import lru_cache, wraps
from graphlib import TopologicalSorter
from typing import Literal

import pynini
from pynini.lib import rewrite
from pynini.lib.byte import BYTE
from pynini.lib.utf8 import VALID_UTF8_CHAR

from kayino import logger
from kayino.constants import EMPTY_SYMBOL, MAX_OUTPUT_STRINGS, SIGMA_SYMBOL
from kayino.phonology.models import (
    LEFT_DELIMITERS,
    NEGATION_OPERATORS,
    RIGHT_DELIMITERS,
    STRING_TO_OPERATOR,
    UNARY_OPERATORS,
    OovToken,
    Operator,
    Pattern,
    Phonology,
    RegexSymbols,
    Symbol,
    Token,
    TokenLike,
)
from kayino.phonology.prebuilt import enforce_single_word, universal_preproc
from kayino.structs.names import structname
from kayino.structs.query import get_structs

"""
## Decorators
"""


def sequence_as_tuple(f: Callable):
    @wraps(f)
    def g(seq):
        t = tuple(seq)
        return f(t)

    return g


"""
## Module-level constants
"""


_pattern_re = re.compile(r"(<[^>]+>)")


class PatternCompileStatus(enum.Enum):
    COMPILED = 0
    TOKENS_IDENTIFIED = 1
    UNRECOGNIZED_TOKENS = 2
    COMPILATION_ERROR = 3


"""
## Symbol table
"""


def symbol_table_for_tokens(
    token_array: Sequence[Token] | None = None,
) -> pynini.SymbolTable:
    """Build a symbol table in inventory order."""
    logger.trace(
        "symbol_table_for_tokens(token_array={!r})",
        token_array,
    )
    return _symbol_table_for_tokens_inner(tuple(token_array))


@sequence_as_tuple
@lru_cache(maxsize=1)
def _symbol_table_for_tokens_inner(
    token_array: tuple[Token, ...] | None = None,
) -> pynini.SymbolTable:
    """Reserve label zero for epsilon before assigning token labels."""
    logger.trace(
        "_symbol_table_for_tokens_inner(token_array={!r})",
        token_array,
    )

    logger.trace("pynini.SymbolTable()")
    sym_table = pynini.SymbolTable()
    logger.trace(
        "SymbolTable.add_symbol(table={!r}, symbol={!r}, key={!r})",
        sym_table,
        EMPTY_SYMBOL,
        0,
    )
    sym_table.add_symbol(EMPTY_SYMBOL, key=0)
    if token_array:
        for token in token_array:
            logger.trace(
                "SymbolTable.add_symbol(table={!r}, symbol={!r})",
                sym_table,
                token.string,
            )
            sym_table.add_symbol(token.string)
    return sym_table


@lru_cache
def get_sigma(
    use_symbol_table: bool = False,
    registry: Phonology | None = None,
) -> pynini.Fst:
    """Compile the alphabet using Unicode characters or inventory tokens."""
    logger.trace(
        "get_sigma(use_symbol_table={!r}, registry={!r})",
        use_symbol_table,
        registry,
    )
    if registry is None:
        return VALID_UTF8_CHAR
    else:
        token_array = get_structs(
            struct_type_name=structname(Token),
            registry=registry,
        )
        if not token_array:
            logger.trace(
                "pynini.accep(astring={!r})",
                "",
            )
            return pynini.accep("")
        if use_symbol_table:
            sym_table = symbol_table_for_tokens(token_array)
        else:
            sym_table = None
        acceptors = []
        for token in token_array:
            logger.trace(
                "pynini.accep(astring={!r}, token_type={!r})",
                token.string,
                sym_table,
            )
            acceptors.append(
                pynini.accep(
                    token.string,
                    token_type=sym_table,
                )
            )
        logger.trace(
            "pynini.union(operands={!r})",
            acceptors,
        )
        sigma = pynini.union(*acceptors)
    return sigma


@lru_cache(maxsize=1)
def byte_star() -> pynini.Fst:
    """Accept any sequence of byte labels."""
    logger.trace("byte_star()")
    logger.trace(
        "pynini.closure(fst={!r})",
        BYTE,
    )
    byte_star = pynini.closure(BYTE)
    return byte_star


@lru_cache
def get_sigma_star(
    use_symbol_table: bool = False,
    registry: Phonology | None = None,
) -> pynini.Fst:
    """Accept zero or more members of the compilation alphabet."""
    logger.trace(
        "get_sigma_star(use_symbol_table={!r}, registry={!r})",
        use_symbol_table,
        registry,
    )
    sigma = get_sigma(
        use_symbol_table=use_symbol_table,
        registry=registry,
    )
    logger.trace(
        "pynini.closure(fst={!r})",
        sigma,
    )
    return pynini.closure(sigma)


"""
## Tokenization
"""


@lru_cache(maxsize=1)
def _symbol_regex(registry: Phonology) -> re.Pattern:
    """Build a splitter that prefers longer registered symbols."""
    logger.trace(
        "_symbol_regex(registry={!r})",
        registry,
    )
    user_symbols = [
        symbol.string
        for symbol in get_structs(
            structname(Symbol),
            registry,
        )
    ]

    regex_symbols = [re.escape(item.value.string) for item in RegexSymbols]
    return re.compile(
        "("
        + "|".join(
            sorted(
                user_symbols + regex_symbols,
                key=len,
                reverse=True,
            )
        )
        + ")",
    )


@lru_cache(maxsize=1)
def _operator_regex() -> re.Pattern:
    """Build a splitter for the supported regex operators."""
    logger.trace("_operator_regex()")
    regex_symbols = [re.escape(item.value.string) for item in RegexSymbols]
    return re.compile(
        "("
        + "|".join(
            sorted(
                regex_symbols,
                key=len,
                reverse=True,
            )
        )
        + ")",
    )


@sequence_as_tuple
@lru_cache(maxsize=1)
def get_symbol_map(symbol_array: Sequence[Symbol]) -> dict[str, Symbol]:
    """Index registered symbols by their surface strings."""
    logger.trace(
        "get_symbol_map(symbol_array={!r})",
        symbol_array,
    )
    return {symbol.string: symbol for symbol in symbol_array}


def tokenize_str(
    text: str | None,
    registry: Phonology | None = None,
    no_patterns_or_regex: bool = False,
) -> tuple[TokenLike, ...]:
    """Normalize text and classify registered symbols, operators, and other characters."""

    logger.trace(
        "tokenize_str(text={!r}, registry={!r}, no_patterns_or_regex={!r})",
        text,
        registry,
        no_patterns_or_regex,
    )

    enforce_single_word(text)

    if not text:
        return tuple()

    # since <SIGMA> matches a <PatternName> shape,
    # eagerly convert it to the dot operator to prevent
    # any spurious errors
    text = text.replace(
        SIGMA_SYMBOL,
        RegexSymbols.DOT.value.string,
    )

    text = universal_preproc(text)
    regex_operators = _operator_regex()
    if registry is None:
        if pattern_hits := _pattern_re.findall(text):
            raise ValueError(
                f"Expected only plain tokens but got patterns: {pattern_hits}"
            )

    if no_patterns_or_regex:
        if pattern_hits := _pattern_re.findall(text):
            raise ValueError(
                f"Expected only plain tokens but got patterns: {pattern_hits}"
            )
        if regex_hits := regex_operators.findall(text):
            raise ValueError(
                f"Expected only plain tokens but got regex operatorrs: {regex_hits}"
            )

    if registry is not None:
        symbol_regex = _symbol_regex(registry)
        symbol_map = get_symbol_map(
            get_structs(
                struct_type_name=structname(Symbol),
                registry=registry,
            )
        )
    else:
        symbol_regex = regex_operators
        symbol_map = {}
    tokenized = []
    split_by_tokens = symbol_regex.split(text)
    for word in split_by_tokens:
        if not word.strip():
            continue
        if word in symbol_map:
            tokenized.append(symbol_map[word])
        elif regex_operators.fullmatch(word):
            tokenized.append(STRING_TO_OPERATOR[word])
        else:
            for char in word:
                tokenized.append(OovToken(string=char))

    return tuple(tokenized)


"""
## Recursive descent parser
"""


def _interpret_unary_operator(fst: pynini.Fst, token: Operator) -> pynini.Fst:
    """Apply a postfix quantifier to one compiled factor."""
    logger.trace(
        "_interpret_unary_operator(fst={!r}, token={!r})",
        fst,
        token,
    )
    if token == RegexSymbols.OPTIONAL.value:
        logger.trace(
            "Fst.ques(fst={!r})",
            fst,
        )
        return fst.ques
    if token == RegexSymbols.PLUS.value:
        logger.trace(
            "Fst.plus(fst={!r})",
            fst,
        )
        return fst.plus
    if token == RegexSymbols.STAR.value:
        logger.trace(
            "Fst.star(fst={!r})",
            fst,
        )
        return fst.star
    raise ValueError(f"Unknown unary operator: {token!r}")


def _atom_to_fst(
    token: TokenLike,
    registry: Phonology | None = None,
    sym_table: pynini.SymbolTable | None = None,
) -> pynini.Fst:
    """Compile a literal, wildcard, or named pattern reference."""
    logger.trace(
        "_atom_to_fst(token={!r}, registry={!r}, sym_table={!r})",
        token,
        registry,
        sym_table,
    )
    if token.kind == "pattern":
        if registry is None:
            raise ValueError(f"Cannot compile pattern {token} without registry")
        pattern_map = _init_patterns(
            registry=registry,
            use_symbol_table=sym_table is not None,
        )
        return pattern_map[token.string]
    if token is RegexSymbols.DOT.value:
        return get_sigma(
            registry=registry,
            use_symbol_table=sym_table is not None,
        )
    logger.trace(
        "pynini.accep(astring={!r}, token_type={!r})",
        token.string,
        sym_table,
    )
    return pynini.accep(token.string, token_type=sym_table)


def _parse_factor_sequence(
    tokens: list[Token],
    i: int,
    registry: Phonology | None = None,
    sym_table: pynini.SymbolTable | None = None,
) -> tuple[list[pynini.Fst], int]:
    """Compile factors up to a postfix operator, alternation, or right delimiter."""
    logger.trace(
        "_parse_factor_sequence(tokens={!r}, i={!r}, registry={!r}, sym_table={!r})",
        tokens,
        i,
        registry,
        sym_table,
    )
    fsas: list[pynini.Fst] = []
    end_tokens = RIGHT_DELIMITERS + UNARY_OPERATORS + (RegexSymbols.UNION.value,)

    while i < len(tokens):
        tok = tokens[i]
        if tok in end_tokens:
            break
        if tok in LEFT_DELIMITERS:
            f, i = _parse_delimited_factor(
                tokens,
                i,
                registry,
                sym_table=sym_table,
            )
            fsas.append(f)
        else:
            fsas.append(
                _atom_to_fst(
                    tok,
                    registry,
                    sym_table=sym_table,
                )
            )
            i += 1
    return fsas, i


def _parse_delimited_factor(
    tokens: list[Token],
    i: int,
    registry: Phonology | None = None,
    sym_table: pynini.SymbolTable | None = None,
) -> tuple[pynini.Fst, int]:
    """Compile a group or character class and consume its closing delimiter."""
    logger.trace(
        "_parse_delimited_factor(tokens={!r}, i={!r}, registry={!r}, sym_table={!r})",
        tokens,
        i,
        registry,
        sym_table,
    )
    left = tokens[i]
    i += 1
    if left == RegexSymbols.LEFT_BRACKET.value:
        negated = i < len(tokens) and tokens[i] in NEGATION_OPERATORS
        if negated:
            negation_symbol = tokens[i]
            i += 1
        factors, i = _parse_factor_sequence(
            tokens,
            i,
            registry,
            sym_table=sym_table,
        )
        logger.trace(
            "pynini.union(operands={!r})",
            factors,
        )
        inner = pynini.union(*factors)
        if negated:
            if negation_symbol == RegexSymbols.ALPHABET_NEGATION.value:
                if registry is None:
                    raise ValueError("Alphabet negation requires a Phonology")
                sigma = get_sigma(
                    registry=registry,
                    use_symbol_table=sym_table is not None,
                )
            else:
                if sym_table is not None:
                    raise ValueError("Char negation not valid in SymbolTable mode")
                sigma = VALID_UTF8_CHAR

            logger.trace(
                "pynini.difference(fst1={!r}, fst2={!r})",
                sigma,
                inner,
            )
            inner = pynini.difference(
                sigma,
                inner,
            )
        expected = RegexSymbols.RIGHT_BRACKET.value
    elif left == RegexSymbols.LEFT_PAREN.value:
        inner, i = _parse_expression(
            tokens,
            i,
            registry,
            sym_table=sym_table,
        )
        expected = RegexSymbols.RIGHT_PAREN.value
    else:
        raise ValueError(f"Unexpected left delimiter: {left!r}")

    if len(tokens) <= i:
        raise ValueError(f"No matching right delimiter for {left!r}")
    if tokens[i] != expected:
        raise ValueError(f"Expected '{expected}' but got '{tokens[i]}'")

    return inner, i + 1


def _parse_term(
    tokens: list[Token],
    i: int,
    registry: Phonology | None = None,
    sym_table: pynini.SymbolTable | None = None,
) -> tuple[pynini.Fst, int]:
    """Compile a concatenation and apply postfix operators to their factors."""
    logger.trace(
        "_parse_term(tokens={!r}, i={!r}, registry={!r}, sym_table={!r})",
        tokens,
        i,
        registry,
        sym_table,
    )
    if len(tokens) <= i:
        raise ValueError(f"Expected term following operator {tokens[i - 1]}")
    end_tokens = RIGHT_DELIMITERS + (RegexSymbols.UNION.value,)
    if tokens[i] in end_tokens:
        raise ValueError(f"Unexpected {tokens[i]!r} token at start of term")
    fsas: list[pynini.Fst] = []

    while i < len(tokens) and tokens[i] not in end_tokens:
        factor_list, i = _parse_factor_sequence(
            tokens,
            i,
            registry,
            sym_table=sym_table,
        )
        if i < len(tokens) and tokens[i] in UNARY_OPERATORS:
            if not factor_list:
                raise ValueError("Unary operator with no preceding factor")
            factor_list[-1] = _interpret_unary_operator(factor_list[-1], tokens[i])
            i += 1
        fsas.extend(factor_list)
    if not fsas:
        raise ValueError("Empty term")
    result = fsas[0]
    for f in fsas[1:]:
        logger.trace(
            "pynini.concat(fst1={!r}, fst2={!r})",
            result,
            f,
        )
        result = pynini.concat(result, f)
    return result, i


def _parse_expression(
    tokens: list[Token],
    i: int,
    registry: Phonology | None = None,
    sym_table: pynini.SymbolTable | None = None,
) -> tuple[pynini.Fst, int]:
    """Compile alternation across terms and return the next token index."""
    logger.trace(
        "_parse_expression(tokens={!r}, i={!r}, registry={!r}, sym_table={!r})",
        tokens,
        i,
        registry,
        sym_table,
    )
    term, i = _parse_term(
        tokens,
        i,
        registry,
        sym_table=sym_table,
    )
    terms = [term]
    while i < len(tokens) and tokens[i] == RegexSymbols.UNION.value:
        i += 1
        t, i = _parse_term(
            tokens,
            i,
            registry,
            sym_table=sym_table,
        )
        terms.append(t)
        if i >= len(tokens) or tokens[i] in RIGHT_DELIMITERS:
            break
    logger.trace(
        "pynini.union(operands={!r})",
        terms,
    )
    return pynini.union(*terms), i


def _parse_tokens(
    tokens: list[Token],
    registry: Phonology | None = None,
    sym_table: pynini.SymbolTable | None = None,
) -> pynini.Fst:
    """Compile a complete token sequence and reject leftover tokens."""
    logger.trace(
        "_parse_tokens(tokens={!r}, registry={!r}, sym_table={!r})",
        tokens,
        registry,
        sym_table,
    )
    fst, end = _parse_expression(
        tokens,
        0,
        registry,
        sym_table=sym_table,
    )

    if end != len(tokens):
        raise ValueError(f"Leftover tokens after parse: {tokens[end:]}")
    return fst


def _parse_pattern(
    pattern_str: str,
    registry: Phonology | None = None,
    sym_table: pynini.SymbolTable | None = None,
) -> pynini.Fst:
    """Tokenize and compile a pattern, accepting epsilon for empty input."""
    logger.trace(
        "_parse_pattern(pattern_str={!r}, registry={!r}, sym_table={!r})",
        pattern_str,
        registry,
        sym_table,
    )
    toks = tokenize_str(pattern_str, registry)
    if not toks:
        logger.trace(
            "pynini.accep(astring={!r}, token_type={!r})",
            "",
            sym_table,
        )
        return pynini.accep("", token_type=sym_table)

    fst = _parse_tokens(
        toks,
        registry,
        sym_table=sym_table,
    )
    logger.trace(
        "Fst.optimize(fst={!r})",
        fst,
    )
    fst.optimize()
    return fst


"""
### Pattern initialization
"""


@lru_cache(maxsize=1)
def _init_patterns(
    registry: Phonology,
    use_symbol_table: bool = False,
) -> dict[str, pynini.Fst]:
    """Expand and compile registered patterns in dependency order."""
    logger.trace(
        "_init_patterns(registry={!r}, use_symbol_table={!r})",
        registry,
        use_symbol_table,
    )
    dependency_graph = defaultdict(set)
    pattern_array = get_structs(
        struct_type_name=structname(Pattern),
        registry=registry,
    )
    for pattern in pattern_array:
        subpatterns = _pattern_re.findall(pattern.value)
        dependency_graph[pattern.string] = set(subpatterns)

    topo_sort = TopologicalSorter(dependency_graph)
    sorted_patterns = topo_sort.static_order()
    pattern_map: dict[str, Pattern] = {
        pattern.string: pattern for pattern in pattern_array
    }

    expanded_patterns: dict[str, str] = {}
    compiled_patterns = {}

    # successively replace patterns with flattened string values
    # and compile each to an FSA
    for pattern in sorted_patterns:
        expanded = pattern_map[pattern].value
        for subpattern in dependency_graph[pattern]:
            expanded = expanded.replace(subpattern, expanded_patterns[subpattern])
        expanded_patterns[pattern] = expanded

        pattern_fsa = fsa(
            expanded,
            registry=registry,
            use_symbol_table=use_symbol_table,
        )
        compiled_patterns[pattern] = pattern_fsa

    return compiled_patterns


"""
### String -> FSA
"""


@lru_cache(maxsize=16384)
def fsa(
    text: str,
    registry: Phonology | None = None,
    use_symbol_table: bool = False,
) -> pynini.Fst:
    """Compile a pattern with byte labels or registered symbol-table labels."""

    logger.trace(
        "fsa(text={!r}, registry={!r}, use_symbol_table={!r})",
        text,
        registry,
        use_symbol_table,
    )

    enforce_single_word(text)

    if use_symbol_table:
        if registry is None:
            raise ValueError("Phonology needed for symbol table compilation")
        sym_table = symbol_table_for_tokens(
            get_structs(
                registry=registry,
                struct_type_name=structname(Token),
            )
        )
    else:
        sym_table = None

    return _parse_pattern(
        text,
        registry,
        sym_table=sym_table,
    )


"""
### FSA -> string
"""


def decode_labels(
    label_iter,
    sym_table: pynini.SymbolTable | None = None,
) -> str:

    if sym_table is None:
        wordbuf = array("B")
    else:
        wordbuf = ""
    for label in label_iter:
        if label == 0:
            continue
        if sym_table:
            symbol = sym_table.find(label)
            wordbuf += symbol
        else:
            wordbuf.append(label)
    if sym_table:
        word = wordbuf
    else:
        word = wordbuf.tobytes().decode("utf8")
    return word


def fsm_strings_and_weights(
    fst: pynini.Fst,
    registry: Phonology | None = None,
    project: Literal["input", "output"] = "output",
    nshortest: int = MAX_OUTPUT_STRINGS,
    use_symbol_table: bool = False,
) -> list[tuple[str, float]]:
    """Decode unique projected strings and return them in weight order."""
    logger.trace(
        "fsm_strings_and_weights(fst={!r}, registry={!r}, project={!r}, nshortest={!r}, use_symbol_table={!r})",
        fst,
        registry,
        project,
        nshortest,
        use_symbol_table,
    )
    if use_symbol_table:
        sym_table = symbol_table_for_tokens(
            get_structs(
                registry=registry,
                struct_type_name=structname(Token),
            )
        )
    else:
        sym_table = None

    logger.trace(
        "pynini.project(fst={!r}, project_type={!r})",
        fst,
        project,
    )
    projected = pynini.project(fst, project_type=project)
    if nshortest is not None:
        logger.trace(
            "rewrite.lattice_to_nshortest(lattice={!r}, nshortest={!r})",
            projected,
            nshortest,
        )
        projected = rewrite.lattice_to_nshortest(projected, nshortest=nshortest)
    seen: set[str] = set()
    decoded: list[tuple[str, float]] = []
    logger.trace(
        "Fst.paths(fst={!r})",
        projected,
    )
    path_iter = projected.paths()
    while not path_iter.done():
        word = decode_labels(
            path_iter.olabels(),
            sym_table=sym_table,
        )
        if word not in seen:
            seen.add(word)
            decoded.append((word, float(path_iter.weight())))
        path_iter.next()
    decoded.sort(key=lambda t: t[1])
    return decoded


def fsm_strings(
    fst: pynini.Fst,
    registry: Phonology | None = None,
    project: Literal["input", "output"] = "output",
    nshortest: int = MAX_OUTPUT_STRINGS,
    use_symbol_table: bool = False,
) -> list[str]:
    return [
        s
        for s, _ in fsm_strings_and_weights(
            fst=fst,
            registry=registry,
            project=project,
            nshortest=nshortest,
            use_symbol_table=use_symbol_table,
        )
    ]


def fsm_string(
    fst: pynini.Fst,
    registry: Phonology | None = None,
    project: Literal["input", "output"] = "output",
    use_symbol_table: bool = False,
) -> str:
    strings = fsm_strings(
        fst=fst,
        registry=registry,
        project=project,
        nshortest=1,
        use_symbol_table=use_symbol_table,
    )
    if len(strings) != 1:
        raise ValueError(f"Expected single string, got {strings}")
    return strings[0]


def filter_strings_by_pattern(
    input_fsa: pynini.Fst,
    pattern_fsa: pynini.Fst,
    registry: Phonology | None = None,
    use_symbol_table: bool = False,
) -> list[str]:
    """Decode strings in the intersection of the input and pattern acceptors."""
    logger.trace(
        "filter_strings_by_pattern(input_fsa={!r}, pattern_fsa={!r}, registry={!r}, use_symbol_table={!r})",
        input_fsa,
        pattern_fsa,
        registry,
        use_symbol_table,
    )
    logger.trace(
        "pynini.intersect(fst1={!r}, fst2={!r})",
        input_fsa,
        pattern_fsa,
    )
    intersection = pynini.intersect(
        input_fsa,
        pattern_fsa,
    )
    logger.trace(
        "Fst.optimize(fst={!r})",
        intersection,
    )
    return fsm_strings(
        intersection.optimize(),
        registry,
        use_symbol_table=use_symbol_table,
    )
