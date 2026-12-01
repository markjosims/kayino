"""Normalization spec commands and transformations of their ordered references."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from attrs import evolve

from kayino.models import Arguments, CommandMeta, StructMeta
from kayino.phonology.models import NormalizationSpec, NormStep, Pattern
from kayino.phonology.selection import NoActiveSpecError, get_active_spec
from kayino.repl.captures import pattern_string, word
from kayino.structs.add_hooks import unique_by
from kayino.structs.names import structname
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState


def append_reference(
    references: tuple[str, ...],
    reference: str,
) -> tuple[str, ...]:
    """Append a reference to preserve the requested order."""
    return (*references, reference)


def pop_reference(
    references: tuple[str, ...],
    reference: str,
) -> tuple[str, ...]:
    """Remove occurrences of the requested reference."""
    return tuple(value for value in references if value != reference)


def validate_references(
    spec: NormalizationSpec,
    state: ProjectState,
) -> None:
    """Require every referenced step and pattern to exist in phonology."""
    for name in spec.steps:
        fetch_struct(
            structname(NormStep),
            "name",
            name,
            state.phonology,
        )
    for pattern in spec.licit_patterns:
        fetch_struct(
            structname(Pattern),
            "string",
            pattern,
            state.phonology,
        )


def select_spec(
    arguments: Arguments,
    state: ProjectState,
) -> tuple[NormalizationSpec, Arguments]:
    """Use the active spec and convert the selected field to a mutation."""
    item = get_active_spec(state)
    if item is None:
        raise NoActiveSpecError
    field = arguments["field"]
    return item, {field: arguments["name"] if field == "steps" else arguments["string"]}


def activate(
    arguments: Arguments,
    state: ProjectState,
) -> tuple[str, ProjectState]:
    """Set the named normalization spec or display the current selection."""
    if name := arguments.get("name"):
        spec = fetch_struct(
            structname(NormalizationSpec),
            "name",
            name,
            state.phonology,
        )
        return f"Set active spec to {name}", evolve(
            state,
            active_spec=spec.name,
        )
    spec = get_active_spec(state)
    if spec is None:
        raise NoActiveSpecError
    return f"Current active spec: {spec}", state


def convert_spec_field(captures: Arguments) -> Arguments:
    """Translate aliases in the spec command to actual field names."""
    field = "steps" if captures["field"] in {"step", "stp"} else "licit_patterns"
    return {**captures, "field": field}


def spec_pattern(subverb: str) -> str:
    """Build the active-spec command from the two supported field selectors."""
    pattern = pattern_string.format(argname="string")
    fields = (
        rf"(?P<field>ste?p) \s+ {word.format(argname='name')}|"
        rf"(?P<field>pat(tern)?s?|lp) \s+ {pattern}"
    )
    return rf"((?P<verb>spec) \s+ (?P<subverb>{subverb}) \s+ ({fields}))"


norm_spec_meta = StructMeta(
    model=NormalizationSpec,
    aliases=("normspec", "spec", "NormalizationSpec"),
    commands={
        ("add",): CommandMeta(pattern=word.format(argname="name")),
        ("remove",): CommandMeta(pattern=word.format(argname="name")),
        ("list",): CommandMeta(),
        ("spec", "append"): CommandMeta(
            pattern=spec_pattern("app(end)?"),
            convert=convert_spec_field,
            mutation=select_spec,
        ),
        ("spec", "pop"): CommandMeta(
            pattern=spec_pattern("p(op)?"),
            convert=convert_spec_field,
            mutation=select_spec,
        ),
        ("spec", "activate"): CommandMeta(
            pattern=rf"((?P<verb>spec) \s+ (?P<subverb>act(ivate)?) (\s+ {word.format(argname='name')})?)",
            handler=activate,
        ),
    },
    item_checks=(validate_references,),
    collection_checks=(
        partial(
            unique_by,
            struct_type=NormalizationSpec,
            field="name",
        ),
    ),
    mutations={
        (field, operation): transform
        for field in ("steps", "licit_patterns")
        for operation, transform in (
            ("append", append_reference),
            ("pop", pop_reference),
        )
    },
)
