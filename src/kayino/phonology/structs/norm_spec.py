"""Normalization spec commands and transformations of their ordered references."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Literal

from attrs import evolve

from kayino.models import CommandMeta, StructMeta
from kayino.phonology.models import NormalizationSpec, Pattern, Rewrite
from kayino.phonology.selection import NoActiveSpecError, get_active_spec
from kayino.repl.captures import pattern_string_cap, word_cap
from kayino.structs.item_hooks import unique_by, validate_references
from kayino.structs.names import structname
from kayino.structs.query import fetch_struct

if TYPE_CHECKING:
    from kayino.project import ProjectState

rewrite_ref_partial = partial(
    validate_references,
    reference_field="steps",
    reference_type="array",
    foreign_type=Rewrite,
    foreign_id_field="name",
)
pattern_ref_partial = partial(
    validate_references,
    reference_field="licit_patterns",
    reference_type="array",
    foreign_type=Pattern,
    foreign_id_field="string",
)


def select_spec(
    arguments: dict,
    state: ProjectState,
) -> tuple[NormalizationSpec, dict]:
    """Use the active spec and convert the selected field to a mutation."""
    item = get_active_spec(state)
    if item is None:
        raise NoActiveSpecError
    field = arguments["field"]
    return item, {field: arguments["name"] if field == "steps" else arguments["string"]}


def activate(
    arguments: dict,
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


def convert_spec_field(captures: dict) -> dict:
    """Translate aliases in the spec command to actual field names."""
    field = "steps" if captures["field"] in {"step", "stp"} else "licit_patterns"
    return {**captures, "field": field}


def spec_pattern() -> str:
    """Build the active-spec command from the two supported field selectors."""
    pattern = pattern_string_cap.format(argname="string")
    fields = (
        rf"(((?P<field>ste?p) \s+ {word_cap.format(argname='name')})|"
        rf"((?P<field>pat(tern)?s?|lp) \s+ {pattern}))"
    )
    return fields


norm_spec_meta = StructMeta(
    model=NormalizationSpec,
    aliases=("normspec", "spec", "NormalizationSpec"),
    commands={
        ("add",): CommandMeta(pattern=word_cap.format(argname="name")),
        ("remove",): CommandMeta(pattern=word_cap.format(argname="name")),
        ("list",): CommandMeta(),
        ("append",): CommandMeta(
            pattern=spec_pattern(),
            convert=convert_spec_field,
            mutation=select_spec,
        ),
        ("pop",): CommandMeta(
            pattern=spec_pattern(),
            convert=convert_spec_field,
            mutation=select_spec,
        ),
        ("spec", "activate"): CommandMeta(
            pattern=rf"((?P<verb>spec) \s+ (?P<subverb>act(ivate)?) (\s+ {word_cap.format(argname='name')})?)",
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
)
