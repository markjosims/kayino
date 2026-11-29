"""Persistence commands for the whole project."""

import json
from pathlib import Path

from attrs import asdict
from cattrs import structure
from prompt_toolkit.formatted_text import FormattedText

from kayino.models import CommandMeta, StateLoadError, StateSaveError
from kayino.project import ProjectState


def handle_save(
    kwargs: dict[str, str],
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Serialize the entire project as a JSON file."""
    path = kwargs["path"]
    try:
        Path(path).with_suffix(".json").write_text(
            json.dumps(
                asdict(state),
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
        state = structure(
            state_data,
            ProjectState,
        )
    except Exception as e:
        raise StateLoadError(f"{path}: {e}") from e
    return f"Loaded {path}!", state


commands = {
    ("save",): CommandMeta(
        pattern=r"((?P<verb>save) \s+(?P<path>.*))",
        handler=handle_save,
    ),
    ("load",): CommandMeta(
        pattern=r"((?P<verb>load) \s+(?P<path>.*))",
        handler=handle_load,
    ),
}
