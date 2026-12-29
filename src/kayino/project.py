from __future__ import annotations

import json
from collections.abc import Mapping
from functools import partial
from pathlib import Path
from typing import TypeAliasType, get_args

from attrs import asdict, field, make_class
from cattrs import structure
from frozendict import frozendict
from prompt_toolkit.formatted_text import FormattedText

from kayino.asr.commands import commands as asr_commands
from kayino.corpus.commands import commands as corpus_commands
from kayino.corpus.models import corpus_types
from kayino.models import (
    CommandMeta,
    StateLoadError,
    StateSaveError,
    StructMeta,
    StructType,
)
from kayino.morphology.core import apply_compilers as morphology_apply_compilers
from kayino.morphology.models import morphology_types
from kayino.phonology.commands import commands as phonology_commands
from kayino.phonology.core import apply_compilers as phonology_apply_compilers
from kayino.phonology.core import named_apply_handler
from kayino.phonology.hooks import phonology_checks, validate_pattern
from kayino.phonology.models import FsaValue, phonology_types
from kayino.structs.declarations import collect_structs
from kayino.structs.names import structname

_PROJECT_FIELDS = {
    "active_spec": field(
        type=str | None,
        default=None,
    )
}

structs = collect_structs(
    (
        *phonology_types,
        *corpus_types,
        *morphology_types,
    ),
    apply_handlers={
        model: named_apply_handler(
            model,
            compiler,
        )
        for model, compiler in (
            phonology_apply_compilers | morphology_apply_compilers
        ).items()
    },
    checks=phonology_checks,
    field_checks={
        FsaValue: lambda name: partial(
            validate_pattern,
            validated_field=name,
        )
    },
)


def _state_type(
    declarations: tuple[StructMeta, ...],
) -> tuple[type, dict[str, list[str]]]:
    """Build one frozen state field per collection and retain the save format."""
    by_type = {meta.model: meta for meta in declarations}
    unions: dict[StructType, StructType] = {}
    for model in by_type:
        if isinstance(model, TypeAliasType):
            for member in get_args(model.__value__):
                if member in unions:
                    raise ValueError(f"Multiple collections own {member}")
                unions[member] = model

    attributes = {}
    save_sections: dict[str, list[str]] = {}
    for model in by_type:
        if model in unions:
            continue
        name = structname(model)
        if name in attributes or name in _PROJECT_FIELDS:
            raise ValueError(f"Duplicate project field {name}")
        attributes[name] = field(
            type=tuple[model, ...],
            default=(),
        )
        section = model.__module__.split(".")[1]
        save_sections.setdefault(section, []).append(name)

    project = make_class(
        "ProjectState",
        attributes | _PROJECT_FIELDS,
        class_body={
            "__doc__": "An immutable project with a tuple for each stored struct family.",
            "struct_metadata": frozendict(by_type),
            "struct_unions": frozendict(unions),
        },
        frozen=True,
        slots=True,
    )
    return project, save_sections


ProjectState, _save_sections = _state_type(structs)


def _saved_project(state: ProjectState) -> dict:
    """Group flat fields under their existing JSON section names."""
    values = asdict(state)
    sections = {
        section: {name: values.pop(name) for name in names}
        for section, names in _save_sections.items()
    }
    return sections | values


def _loaded_project(data: Mapping) -> ProjectState:
    """Read existing sectioned JSON into the flat runtime state."""
    values = dict(data)
    for section in _save_sections:
        if section not in values:
            continue
        saved = values.pop(section)
        if not isinstance(saved, Mapping):
            raise ValueError(f"Expected an object for {section}")
        if duplicate := values.keys() & saved.keys():
            raise ValueError(f"Duplicate saved project fields: {sorted(duplicate)}")
        values.update(saved)
    return structure(
        values,
        ProjectState,
    )


def handle_save(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Serialize the entire project as a JSON file."""
    path = kwargs["path"]
    try:
        Path(path).with_suffix(".json").write_text(
            json.dumps(
                _saved_project(state),
                indent=2,
                ensure_ascii=True,
            )
        )
    except Exception as e:
        raise StateSaveError(f"{path}: {e}") from e

    return f"Saved to {path}!", state


def handle_load(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Read a project in the current JSON format."""
    path = kwargs["path"]
    try:
        state_data = json.loads(Path(path).with_suffix(".json").read_bytes())
        state = _loaded_project(state_data)
    except Exception as e:
        raise StateLoadError(f"{path}: {e}") from e
    return f"Loaded {path}!", state


project_commands = {
    ("save",): CommandMeta(
        pattern=r"((?P<verb>save) \s+(?P<path>.*))",
        handler=handle_save,
    ),
    ("load",): CommandMeta(
        pattern=r"((?P<verb>load) \s+(?P<path>.*))",
        handler=handle_load,
    ),
}

commands = {
    **phonology_commands,
    **corpus_commands,
    **project_commands,
    **asr_commands,
}
