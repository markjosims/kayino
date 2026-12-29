"""Verify the inputs that invalidate phonology compilation caches."""

from attrs import evolve

from kayino.corpus.models import TextRecord
from kayino.phonology.acceptor import fsa
from kayino.phonology.core import compile_rewrite, normalize
from kayino.phonology.models import NormalizationSpec, Pattern, Rewrite, Token
from kayino.project import ProjectState


def test_unrelated_project_edits_reuse_fst_caches() -> None:
    """Only the relevant symbols, spec, and referenced rewrites affect a result."""
    symbols = (
        Token("a"),
        Token("b"),
        Token("c"),
        Pattern(
            "<letters>",
            "a|b|c",
        ),
    )
    rewrite = Rewrite(
        name="swap",
        mapping={"a": "b"},
    )
    spec = NormalizationSpec(
        name="orthography",
        steps=("swap",),
        licit_patterns=("<letters>",),
    )
    state = ProjectState(
        symbol=symbols,
        rewrite=(rewrite,),
        normalizationspec=(spec,),
    )
    acceptor = fsa(
        "a",
        symbols,
    )
    transducers = compile_rewrite(
        rewrite,
        symbols,
    )
    normalized = normalize(
        "a",
        spec,
        state,
    )
    assert normalized.word == "b"
    assert normalized.status == "licit"

    unrelated = evolve(
        state,
        textrecord=(TextRecord(string="text"),),
        normalizationspec=(
            spec,
            NormalizationSpec(name="unrelated"),
        ),
        rewrite=(
            rewrite,
            Rewrite(
                name="unrelated",
                mapping={"b": "c"},
            ),
        ),
    )
    assert (
        fsa(
            "a",
            unrelated.symbol,
        )
        is acceptor
    )
    assert (
        compile_rewrite(
            rewrite,
            unrelated.symbol,
        )
        is transducers
    )
    assert (
        normalize(
            "a",
            spec,
            unrelated,
        )
        is normalized
    )

    edited_rewrite = evolve(
        rewrite,
        mapping={"a": "c"},
    )
    edited = evolve(
        state,
        rewrite=(edited_rewrite,),
    )
    assert (
        compile_rewrite(
            edited_rewrite,
            edited.symbol,
        )
        is not transducers
    )
    assert (
        normalize(
            "a",
            spec,
            edited,
        ).word
        == "c"
    )

    edited_spec = evolve(
        spec,
        steps=(),
    )
    assert (
        normalize(
            "a",
            edited_spec,
            state,
        ).word
        == "a"
    )

    edited_symbols = evolve(
        state,
        symbol=(
            *symbols[:-1],
            Pattern(
                "<letters>",
                "a|c",
            ),
        ),
    )
    assert (
        fsa(
            "a",
            edited_symbols.symbol,
        )
        is not acceptor
    )
    assert (
        normalize(
            "a",
            spec,
            edited_symbols,
        ).status
        == "illicit_pattern"
    )
