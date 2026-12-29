from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from functools import lru_cache, partial
from typing import TYPE_CHECKING, Callable, TypeAliasType, cast

import pynini
from attrs import frozen
from frozendict import frozendict
from prompt_toolkit.formatted_text import FormattedText
from pynini.lib.rewrite import lattice_to_nshortest, lattice_to_strings

from kayino.constants import (
    BOS_PLACEHOLDER,
    EOS_PLACEHOLDER,
    MAX_OUTPUT_STRINGS,
    WORD_EDGE_SYMBOL,
)
from kayino.corpus.shared import retrieve_text
from kayino.models import CommandHandler, FstCompilationError
from kayino.phonology.acceptor import (
    apply_fst_array,
    byte_star,
    filter_strings_by_pattern,
    fsa,
    tokenize_str,
)
from kayino.phonology.models import (
    NormalizationSpec,
    NormalizationStatus,
    NormalizedWord,
    Pattern,
    Symbol,
    Rewrite,
    Token,
)
from kayino.phonology.shared import validate_word
from kayino.repl.styles import TOKEN_STYLES
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


def _compile_rewrite_tau(
    mapping: frozendict[str, str],
    symbols: tuple[Symbol, ...],
) -> tuple[
    tuple[pynini.Fst, ...],
    pynini.Fst | None,
]:
    """
    Compile FSTs that realize the specified intab->outtab mapping. Compiles an array
    `tau_array` which transduces inttabs to a dedicated intermediate symbol,
    and the `postproc_fst` which transduces intermediate symbols to the given outtab.

    For `tau_array`, each FST transduces a set of intabs such that no intab
    is a substring of another intab, sorted by length in descending order such that
    the first FST maps the longest intabs, the second maps the next longest set of
    intabs which are substrings of some intab in the first FST's intab set, and so on.

    E.g. a mapping a > b, b > c, ab -> d will perform the following transductions:

    Intab -> intermediate (stage 1)
    - ab > <%intab_0%>

    Intab -> intermediate (stage 2)
    - a > <%intab_1%>
    - b > <%intab_2%>

    Intermediate -> outtab
    - <%intab_0%> > d
    - <%intab_1%> > b
    - <%intab_2%> > c

    This multi-stage transformation prevents transitivity or bleeding of
    intab->outtab pairs.
    """
    if len(mapping) == 1:
        # special case: for single I/O mappings, no need for two stage application
        # ALSO allow regexes and pattern strings
        intab = list(mapping.keys())[0]
        outtab = mapping[intab]
        tau = pynini.cross(
            fsa(
                text=intab,
                symbols=symbols,
            ),
            fsa(
                text=outtab,
                symbols=symbols,
            ),
        )
        return (tau,), None
    # otherwise regex operators and patterns are not allowed
    for operator in r".?[]<>()|+*":
        for intab, outtab in mapping.items():
            if operator in intab:
                raise ValueError(
                    f"Cannot compile context mapping with regex operators or patterns but got {intab} containing {operator}"
                )
            if operator in outtab:
                raise ValueError(
                    f"Cannot compile context mapping with regex operators or patterns but got {outtab} containing {operator}"
                )

    remaining_intabs = sorted(
        mapping.keys(),
        key=len,
        reverse=True,
    )
    # TODO: add intab symbol to SymbolTable
    # so rewrite can work in SymbolTable mode and not just in char mode
    intab2intermediate = {
        intab: f"<%intab_{i}%>" for i, intab in enumerate(mapping.keys())
    }
    intermediate2outtab = {
        intermediate: mapping[intab]
        for intab, intermediate in intab2intermediate.items()
    }

    tau_array = []

    is_first_iter = True
    while remaining_intabs:
        current_intabs = list()
        for candidate in remaining_intabs:
            if any(candidate in current for current in current_intabs):
                continue
            current_intabs.append(candidate)
        remaining_intabs = [
            intab for intab in remaining_intabs if intab not in current_intabs
        ]

        if is_first_iter and not remaining_intabs:
            # special case: no intab is a substring of any other
            # so there is no need for multi-stage application
            # instead return a simple string map
            tau_pairs = []
            for intab, outtab in mapping.items():
                pair = pynini.cross(
                    fsa(
                        text=intab,
                        symbols=symbols,
                    ),
                    fsa(
                        text=outtab,
                        symbols=symbols,
                    ),
                )
                tau_pairs.append(pair)
            tau_fst = pynini.union(*tau_pairs)
            tau_fst = tau_fst.optimize()
            return (tau_fst,), None

        current_intab2intermediate = {
            intab: intab2intermediate[intab] for intab in current_intabs
        }

        current_tau_pairs = []
        for intab, intermediate in current_intab2intermediate.items():
            pair = pynini.cross(
                fsa(
                    text=intab,
                    symbols=symbols,
                ),
                fsa(
                    text=intermediate,
                    symbols=symbols,
                ),
            )
            current_tau_pairs.append(pair)
        tau_fst = pynini.union(*current_tau_pairs)
        tau_array.append(tau_fst.optimize())

    postproc_fst = pynini.string_map(list(intermediate2outtab.items()))
    postproc_fst.optimize()

    return tuple(tau_array), postproc_fst


def _validate_left_context(text: str) -> str:
    if text == WORD_EDGE_SYMBOL:
        return BOS_PLACEHOLDER
    no_bos = text.lstrip(WORD_EDGE_SYMBOL)
    if WORD_EDGE_SYMBOL in no_bos:
        raise ValueError(
            f"`#` only allowed as first character for left context, got {text}"
        )
    text = text.replace(WORD_EDGE_SYMBOL, BOS_PLACEHOLDER)
    return text


def _validate_right_context(text: str) -> str:
    if text == WORD_EDGE_SYMBOL:
        return EOS_PLACEHOLDER
    no_eos = text.rstrip(WORD_EDGE_SYMBOL)
    if WORD_EDGE_SYMBOL in no_eos:
        raise ValueError(
            f"`#` only allowed as last character for right context, got {text}"
        )
    text = text.replace(WORD_EDGE_SYMBOL, EOS_PLACEHOLDER)
    return text


def compile_rewrite(
    rewrite: Rewrite,
    symbols: tuple[Symbol, ...] | None = None,
) -> tuple[pynini.Fst, ...]:
    """Compile a rewrite against an optional ordered symbol inventory."""
    return _compile_rewrite(
        rewrite,
        symbols,
    )


@lru_cache
def _compile_rewrite(
    rewrite: Rewrite,
    symbols: tuple[Symbol, ...] | None,
) -> tuple[pynini.Fst, ...]:
    """Cache the rewrite's transducers by its data and inventory."""
    tau_array, postproc_fst = _compile_rewrite_tau(
        mapping=rewrite.mapping,
        symbols=symbols,
    )

    left_context_str = _validate_left_context(rewrite.left_context)
    right_context_str = _validate_right_context(rewrite.right_context)

    left_context = fsa(
        text=left_context_str,
        symbols=symbols,
    )
    right_context = fsa(
        text=right_context_str,
        symbols=symbols,
    )

    rewrite_array = []
    for tau in tau_array:
        rewrite_fst = pynini.cdrewrite(
            tau=tau,
            l=left_context,
            r=right_context,
            sigma_star=byte_star(),
        )
        rewrite_fst = rewrite_fst.optimize()
        rewrite_array.append(rewrite_fst)
    if postproc_fst is not None:
        postproc_rewrite = pynini.cdrewrite(
            tau=postproc_fst,
            l="",
            r="",
            sigma_star=byte_star(),
        )
        rewrite_array.append(postproc_rewrite)

    return tuple(rewrite_array)


def test_fits_patterns(
    text: str,
    patterns: tuple[str, ...] | str,
    symbols: tuple[Symbol, ...],
) -> tuple[str, ...] | None:

    if type(patterns) is str:
        patterns = (patterns,)

    try:
        text_fsa = fsa(text=text, symbols=symbols)
    except Exception as e:
        raise FstCompilationError(f"Failed to compile text {text}") from e

    valid_patterns = []
    for pattern_name in patterns:
        pattern = next(
            pattern
            for pattern in symbols
            if isinstance(pattern, Pattern) and pattern.string == pattern_name
        )
        pattern_fsa = fsa(text=pattern.value, symbols=symbols)
        intersection = filter_strings_by_pattern(
            input_fsa=text_fsa,
            pattern_fsa=pattern_fsa,
            symbols=symbols,
        )
        if intersection:
            valid_patterns.append(pattern_name)

    return tuple(valid_patterns)


def intersect_pattern(
    target: str,
    pattern: str,
    symbols: tuple[Symbol, ...],
) -> tuple[str, ...]:
    try:
        pattern_fsa = fsa(text=pattern, symbols=symbols)
    except Exception as e:
        raise FstCompilationError(f"Failed to compile pattern {pattern}") from e

    try:
        target_fsa = fsa(text=target, symbols=symbols)
    except Exception as e:
        raise FstCompilationError(f"Failed to compile target {target}") from e

    intersection = filter_strings_by_pattern(
        input_fsa=target_fsa,
        pattern_fsa=pattern_fsa,
        symbols=symbols,
    )
    return tuple(intersection)


def normalize_sentence(
    text: str,
    spec: NormalizationSpec,
    state: ProjectState,
) -> tuple[NormalizedWord, ...]:
    """Normalize words using the same resolved rewrite sequence."""
    rewrites = _spec_rewrites(
        spec,
        state,
    )
    return tuple(
        _normalize(
            word,
            spec,
            state.symbol,
            rewrites,
        )
        for word in text.split()
    )


def normalize(
    word: str,
    spec: NormalizationSpec,
    state: ProjectState,
) -> NormalizedWord:
    """Resolve the spec's rewrites before entering the normalization cache."""
    return _normalize(
        word,
        spec,
        state.symbol,
        _spec_rewrites(
            spec,
            state,
        ),
    )


def _spec_rewrites(
    spec: NormalizationSpec,
    state: ProjectState,
) -> tuple[Rewrite, ...]:
    """Read only the versions of the rewrites referenced by this spec."""
    return tuple(
        fetch_struct(
            state=state,
            struct_type=Rewrite,
            field="name",
            value=name,
        )
        for name in spec.steps
    )


@lru_cache(maxsize=16384)
def _normalize(
    word: str,
    spec: NormalizationSpec,
    symbols: tuple[Symbol, ...],
    rewrites: tuple[Rewrite, ...],
) -> NormalizedWord:
    """Normalize using immutable values for every input to the cache."""
    word = validate_word(word)

    result = word
    for rewrite in rewrites:
        compiled = compile_rewrite(
            rewrite=rewrite,
            symbols=symbols,
        )
        result_fst = apply_fst_array(
            text=result,
            fst_array=compiled,
            symbols=symbols,
        )
        result = result_fst.string()
    status: NormalizationStatus = "licit"
    status_payload = None

    tokens = tokenize_str(
        text=result,
        symbols=symbols,
        no_patterns_or_regex=True,
    )
    oov_tokens = tuple(token.string for token in tokens if token.kind == "oov")
    if oov_tokens:
        status = "illicit_token"
        status_payload = oov_tokens
        return NormalizedWord(
            result,
            status,
            status_payload,
        )
    valid_patterns = test_fits_patterns(
        text=result,
        patterns=spec.licit_patterns,
        symbols=symbols,
    )
    if not valid_patterns:
        status = "illicit_pattern"
    else:
        status_payload = tuple(valid_patterns)
    return NormalizedWord(
        word=result,
        status=status,
        payload=status_payload,
    )


_token_separator = (TOKEN_STYLES["separator"], ":")


def tokenize_and_format(
    input_str: str,
    symbols: tuple[Symbol, ...],
) -> FormattedText:
    """Render tokens using the REPL styles for symbols and operators."""
    token_list = []
    for word in input_str.split():
        token_list.extend(tokenize_str(word, symbols))
        token_list.append(None)
    format_string_tuples = []
    last = None
    for i, item in enumerate(token_list):
        if item is None:
            if i == len(token_list) - 1:
                # don't add trailing whitespace
                break
            format_string_tuples.append(("", " "))

        elif not item.string:
            pass

        elif isinstance(
            item,
            (Token, Pattern),
        ):
            if last and last.kind != "operator":
                format_string_tuples.append(_token_separator)
            format_string_tuples.append((TOKEN_STYLES["token"], item.string))
        else:
            if last and last.kind != "operator":
                format_string_tuples.append(_token_separator)
            format_string_tuples.append((TOKEN_STYLES[item.kind], item.string))
        last = item
    return FormattedText(format_string_tuples)


@frozen
class CorpusReport:
    oov_occurrences: int
    distinct_oov_characters: int
    licit: int
    illicit_token: int
    compilation_error: int
    illicit_pattern: int


def summarize_corpus(
    texts: Iterable[str],
    spec: NormalizationSpec,
    state: ProjectState,
) -> CorpusReport:
    """Aggregate normalization outcomes over the corpus words."""
    rewrites = _spec_rewrites(
        spec,
        state,
    )
    outcomes: Counter[NormalizationStatus] = Counter()
    oov_occurrences = 0
    oov_characters: set[str] = set()

    for text in texts:
        for word in text.split():
            try:
                result = _normalize(
                    word,
                    spec,
                    state.symbol,
                    rewrites,
                )
                status = result.status
                payload = result.payload
            except FstCompilationError:
                status = "compilation_error"
            else:
                if status == "illicit_token" and payload:
                    oov_occurrences += len(payload)
                    oov_characters.update(payload)
            outcomes[status] += 1

    return CorpusReport(
        oov_occurrences=oov_occurrences,
        distinct_oov_characters=len(oov_characters),
        licit=outcomes["licit"],
        illicit_token=outcomes["illicit_token"],
        compilation_error=outcomes["compilation_error"],
        illicit_pattern=outcomes["illicit_pattern"],
    )


def formatted_lattice_strings(
    lattice: pynini.Fst,
    symbols: tuple[Symbol, ...],
) -> FormattedText:
    result = lattice_to_nshortest(
        lattice=lattice,
        nshortest=MAX_OUTPUT_STRINGS,
    )
    result_strings = lattice_to_strings(result)
    message = []
    for result_str in result_strings:
        formatted_tokens = tokenize_and_format(
            result_str,
            symbols,
        )
        message.extend(formatted_tokens)
        message.append(("", "\n"))
    return FormattedText(message)


type CompiledFsts = tuple[pynini.Fst, ...] | dict[str, tuple[pynini.Fst, ...]]


def handle_apply(
    kwargs: dict[str, str | int],
    state: ProjectState,
    compile_hook: Callable[
        [dict[str, str | int], ProjectState],
        CompiledFsts,
    ],
) -> tuple[FormattedText | str, ProjectState]:
    """Apply one named normalization step to literal or stored text."""
    input_str = retrieve_text(
        kwargs,
        state,
    )
    compiled = compile_hook(
        kwargs=kwargs,
        state=state,
    )
    if type(compiled) is tuple:
        message = _apply_inner(
            fst_array=compiled,
            input_str=input_str,
            state=state,
        )
    elif type(compiled) is dict:
        message = []
        for prefix, fst_array in compiled.items():
            message.append(("", prefix))
            message.append(("", "\n"))
            message.extend(
                _apply_inner(
                    fst_array=fst_array,
                    input_str=input_str,
                    state=state,
                )
            )
    else:
        raise TypeError(
            f"Expected tuple or dict for output of `compile_hook`, got {type(compiled)=}"
        )

    return FormattedText(message), state


def named_apply_handler[T](
    model: type[T] | TypeAliasType,
    compile_item: Callable[[T, ProjectState], CompiledFsts],
) -> CommandHandler:
    """Look up a named item and apply its FSTs to literal or stored text."""

    def compile_named(
        kwargs: dict[str, str | int],
        state: ProjectState,
    ) -> CompiledFsts:
        """Select the compiler input from the command's own collection."""
        item = cast(
            T,
            fetch_struct(
                state,
                model,
                "name",
                kwargs["name"],
            ),
        )
        return compile_item(
            item,
            state,
        )

    return partial(
        handle_apply,
        compile_hook=compile_named,
    )


def _apply_inner(
    fst_array: tuple[pynini.Fst, ...],
    input_str: str,
    state: ProjectState,
) -> FormattedText:
    if (
        not fst_array
        or not isinstance(fst_array, tuple)
        or not isinstance(fst_array[0], pynini.Fst)
    ):
        raise ValueError(f"Expected tuple of FSTs, got {fst_array=}")
    result = apply_fst_array(
        text=input_str,
        fst_array=fst_array,
        symbols=state.symbol,
    )
    message = formatted_lattice_strings(
        result,
        state.symbol,
    )
    return message


def _compile_project_rewrite(
    rewrite: Rewrite,
    state: ProjectState,
) -> tuple[pynini.Fst, ...]:
    """Compile the selected rewrite against the project's symbols."""
    return compile_rewrite(
        rewrite,
        state.symbol,
    )


apply_compilers = {Rewrite: _compile_project_rewrite}
