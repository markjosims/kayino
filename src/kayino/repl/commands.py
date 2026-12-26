"""Dispatch parsed commands to shared operations or domain handlers."""

from typing import TypeAliasType, get_args

from attrs import fields
from prompt_toolkit.contrib.regular_languages.compiler import _CompiledGrammar
from prompt_toolkit.formatted_text import FormattedText

from kayino.models import (
    CommandMeta,
    DuplicateStructError,
    KayinoError,
    StructMeta,
    StructNotFoundError,
)
from kayino.project import ProjectState
from kayino.repl.grammar import parse_invocation
from kayino.repl.render import _rich_table
from kayino.structs.engine import add, remove, update
from kayino.structs.names import structname
from kayino.structs.query import get_collection, ownership_map


def handle_list(
    meta: StructMeta,
    command: CommandMeta,
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """Render the selected collection with its existing table columns."""
    struct_type_name = structname(meta.model)
    struct_array = get_collection(
        state,
        meta.model,
    )
    if command.success is not None:
        return command.success(struct_array), state
    models = (
        get_args(meta.model.__value__)
        if isinstance(
            meta.model,
            TypeAliasType,
        )
        else (meta.model,)
    )
    struct_fields = sorted({field.name for model in models for field in fields(model)})
    locations = ownership_map(state)
    location = locations[meta.model]
    columns = {
        name: render
        for model, registration in state.struct_metadata.items()
        if (
            model is meta.model
            or isinstance(
                model,
                TypeAliasType,
            )
        )
        and locations[model] == location
        for name, render in registration.list_columns.items()
    }
    cols = [*struct_fields, *columns]
    rows = [
        [
            str(
                getattr(
                    item,
                    name,
                    "",
                )
            )
            for name in struct_fields
        ]
        + [render(item) for render in columns.values()]
        for item in struct_array
    ]
    formatted = _rich_table(
        title=struct_type_name,
        cols=cols,
        rows=rows,
    )
    return formatted, state


def _select(
    meta: StructMeta,
    arguments: dict,
    state: ProjectState,
) -> object:
    """Resolve a REPL index or named selector inside the requested type."""
    items = get_collection(
        state,
        meta.model,
    )
    if "index" in arguments:
        index = arguments["index"]
        if 0 <= index < len(items):
            return items[index]
        raise StructNotFoundError(f"Index {index} is out of range")
    field, value = next(iter(arguments.items()))
    field = "string" if field == "pattern" else field
    matches = [
        item
        for item in items
        if getattr(
            item,
            field,
        )
        == value
    ]
    if len(matches) > 1:
        raise DuplicateStructError(
            f"Expected one struct with {field}={value} for {meta.model}"
        )
    if not matches:
        raise StructNotFoundError(f"No struct with {field}={value} for {meta.model}")
    return matches[0]


def _dispatch(
    kwargs: dict,
    command: CommandMeta,
    meta: StructMeta | None,
    state: ProjectState,
) -> tuple[FormattedText | str, ProjectState]:
    """
    Execute one registered command and format its successful result.

    Command lifecycle:
        - Transform data using the `resolve` hook, if applicable
        - Return the output of `command.handler` if specified
            (used for custom commands, e.g. commands other than add/
            remove/update.)
        - If the verb is `list`, return the dedicate list handler output
        - If no `handler` and the command has a `mutation` funct specified,
            resolve the current item and incoming field mutations using
            the given function, pass to `update`, and print a successful result.
                - The `handler` is expected to take care of the command dispatch
                    end-to-end, including generating the output message and
                    returning the updated state.
        - If no `handler` and no `mutation`, then the verb must be `add` or
            `remove`: pass kwargs and state to the relevant dedicated handler.
        - If no `handler` function and a `success` function is present, use
            the `success` function to format the result of the add/remove/update
            operation and return the message along with the updated state.
        - Otherwise if no `handler` and no `success` function either, default to
            rendering the result as a string and return along with the updated state.
    """
    verb = kwargs.pop("verb")
    kwargs.pop(
        "struct",
        None,
    )
    if command.resolve is not None:
        kwargs = command.resolve(
            kwargs,
            state,
        )
    if command.handler is not None:
        return command.handler(
            kwargs,
            state,
        )
    if meta is None:
        raise KayinoError(f"No handler registered for {verb}")
    if verb == "list":
        return handle_list(
            meta,
            command,
            state,
        )
    if command.mutation is not None:
        item, changes = command.mutation(
            kwargs,
            state,
        )
        result, state = update(
            item,
            changes,
            state,
            mutation_type=verb or "update",
        )
    elif verb == "add":
        result, state = add(
            meta.model,
            kwargs,
            state,
        )
    elif verb == "remove":
        result, state = remove(
            _select(
                meta,
                kwargs,
                state,
            ),
            state,
        )
    else:
        raise KayinoError(f"No handler registered for {verb}")
    message = (
        command.success(result) if command.success is not None else f"{verb}: {result}"
    )
    return message, state


def repl_turn(
    user_response: str,
    state: ProjectState,
    grammar: _CompiledGrammar,
) -> tuple[FormattedText | str, ProjectState]:
    """Parse once and execute, preserving the input state on rejected turns."""
    try:
        invocation = parse_invocation(
            user_response,
            grammar,
        )
        if invocation is None:
            return "Could not parse command!", state
    except Exception as error:
        return f"Could not parse command! {error}", state
    try:
        arguments, command, meta = invocation
        return _dispatch(
            arguments,
            command,
            meta,
            state,
        )
    except KayinoError as error:
        return f"{type(error).__name__}: {error}", state
