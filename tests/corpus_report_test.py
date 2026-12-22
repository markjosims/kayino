import string

import pynini
import pytest
from frozendict import frozendict

from kayino.corpus.models import Corpus, TextRecord
from kayino.phonology import core
from kayino.phonology.models import (
    CdrewriteArgs,
    CdrewriteNorm,
    MappingNorm,
    NormalizationSpec,
    Pattern,
    Phonology,
    Token,
)
from kayino.project import ProjectState
from kayino.repl.commands import repl_turn
from kayino.repl.grammar import create_grammar, parse_command
from kayino.repl.styles import STATUS_STYLES


def test_oov_report_counts_normalized_corpus_after_fsa_error(monkeypatch):
    spec = NormalizationSpec("test", steps=("lowercase",), licit_patterns=("<A>",))
    registry = Phonology(
        normalizationspec=(spec,),
        normstep=(
            MappingNorm(
                name="lowercase",
                data=frozendict(
                    {letter.upper(): letter for letter in string.ascii_lowercase}
                ),
            )
        ),
        symbol=(Token("a"), Token("b"), Token("e"), Pattern("<A>", "a")),
    )
    state = ProjectState(
        phonology=registry,
        active_spec=spec.name,
        corpus=Corpus(
            textrecord=tuple(
                TextRecord(text) for text in ("XX", "E", "A", "B", "xY", "A")
            )
        ),
    )
    fsa = core.fsa

    def compile_text(text, registry):
        if text == "e":
            raise pynini.FstStringCompilationError("test compilation failure")
        return fsa(text, registry)

    monkeypatch.setattr(core, "fsa", compile_text)

    message, returned_state = repl_turn("oov report", state, create_grammar())

    assert message.splitlines() == [
        "Corpus report for test",
        "OOV character occurrences: 4",
        "Distinct OOV characters: 2",
        "Licit texts: 2",
        "Texts with OOV tokens: 2",
        "Texts with FSA compilation errors: 1",
        "Texts with illicit patterns: 1",
    ]
    assert returned_state is state


def test_oov_report_with_empty_corpus():
    spec = NormalizationSpec("test")
    state = ProjectState(
        phonology=Phonology(normalizationspec=(spec,)), active_spec=spec.name
    )

    message, returned_state = repl_turn("oov report", state, create_grammar())

    assert message.splitlines() == [
        "Corpus report for test",
        "OOV character occurrences: 0",
        "Distinct OOV characters: 0",
        "Licit texts: 0",
        "Texts with OOV tokens: 0",
        "Texts with FSA compilation errors: 0",
        "Texts with illicit patterns: 0",
    ]
    assert returned_state is state


def test_oov_report_requires_active_spec():
    state = ProjectState()

    message, returned_state = repl_turn("oov report", state, create_grammar())

    assert message.startswith("NoActiveSpecError:")
    assert returned_state is state


@pytest.mark.parametrize("oov_type", ["text", "token"])
@pytest.mark.parametrize("return_type", ["first", "all"])
def test_existing_oov_commands_still_parse(oov_type, return_type):
    assert parse_command(f"oov {oov_type} {return_type}", create_grammar()) == {
        "verb": "oov",
        "oov_type": oov_type,
        "return_type": return_type,
    }


@pytest.mark.parametrize(
    ("oov_type", "message"),
    [
        ("token", "No OOV tokens found."),
        ("text", "No non-licit texts found."),
    ],
)
@pytest.mark.parametrize("return_type", ["first", "all"])
def test_oov_no_matches_has_success_message(oov_type, message, return_type):
    spec = NormalizationSpec("test", licit_patterns=("<A>",))
    registry = Phonology(
        normalizationspec=(spec,),
        symbol=(Token("a"), Pattern("<A>", "a")),
    )
    state = ProjectState(
        phonology=registry,
        active_spec=spec.name,
        corpus=Corpus(textrecord=(TextRecord("a"),)),
    )

    response, returned_state = repl_turn(
        f"oov {oov_type} {return_type}", state, create_grammar()
    )

    assert list(response) == [(STATUS_STYLES.success.value, message)]
    assert returned_state is state
