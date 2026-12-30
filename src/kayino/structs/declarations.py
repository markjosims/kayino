"""Build struct metadata from the operations and constraints a model enables."""

from collections.abc import Callable, Mapping
from functools import partial
from types import NoneType, UnionType
from typing import Annotated, Any, Literal, Union, get_args, get_origin, get_type_hints

from attrs import evolve, resolve_types
from frozendict import frozendict

from kayino.models import (
    CollectionCheck,
    CommandHandler,
    CommandKey,
    CommandMeta,
    FieldRelation,
    ItemCheck,
    Reference,
    StructMeta,
    StructType,
)
from kayino.repl.captures import (
    Capture,
    OptionalCapture,
    arguments,
    capture_converters,
    convert_captures,
    named_apply_args,
    word_or_index_arg,
    word_regex,
)
from kayino.structs.item_hooks import unique_by

type CommonCommand = Literal[True] | str | CommandMeta | None
type CaptureConverter = Callable[[dict[str, Any]], dict[str, Any]]


def struct_options(**options: Any) -> Callable[[type], type]:
    """Attach declaration options to an attrs class for project assembly."""

    def register(model: type) -> type:
        """Keep options on the model class, outside its stored fields."""
        # cattrs needs plain generic field types, particularly for mappings.
        resolve_types(
            model,
            include_extras=False,
        )
        model.__struct_options__ = frozendict(options)
        return model

    return register


def collect_structs(
    declarations: tuple[type | StructMeta, ...],
    *,
    apply_handlers: Mapping[StructType, CommandHandler],
    checks: Mapping[StructType, tuple[ItemCheck, ...]],
    field_checks: Mapping[type, Callable[[str], ItemCheck]],
) -> tuple[StructMeta, ...]:
    """Compile model annotations and bind project-level handlers in declaration order."""
    result = []
    for declaration in declarations:
        meta = (
            declaration
            if isinstance(declaration, StructMeta)
            else _annotated_struct(
                declaration,
                field_checks,
            )
        )
        commands = meta.commands
        if (
            command := commands.get(("apply",))
        ) is not None and command.handler is None:
            handler = apply_handlers.get(meta.model)
            if handler is None:
                raise ValueError(f"No apply compiler declared for {meta.model}")
            commands |= {
                ("apply",): evolve(
                    command,
                    handler=handler,
                )
            }
        result.append(
            evolve(
                meta,
                commands=commands,
                item_checks=meta.item_checks + checks.get(meta.model, ()),
            )
        )
    return tuple(result)


def _annotated_struct(
    model: type,
    field_checks: Mapping[type, Callable[[str], ItemCheck]],
) -> StructMeta:
    """Resolve field captures, optional arguments, and item checks."""
    options = dict(model.__struct_options__)
    captures = {}
    converters = {}
    optional = set()
    checks = []
    for name, annotation in get_type_hints(model, include_extras=True).items():
        if get_origin(annotation) is not Annotated:
            continue
        field_type, *annotations = get_args(annotation)
        for metadata in annotations:
            if isinstance(metadata, Capture):
                captures[name] = metadata.pattern.replace("{argname}", name)
                if get_origin(field_type) in (
                    UnionType,
                    Union,
                ) and NoneType in get_args(field_type):
                    optional.add(name)
                if metadata.convert is not None:
                    converters[name] = metadata.convert
            elif isinstance(metadata, OptionalCapture):
                optional.add(name)
            elif isinstance(metadata, Reference):
                checks.append(metadata)
            elif bind_check := field_checks.get(type(metadata)):
                checks.append(bind_check(name))
    convert = options.pop("convert", None)
    checks.extend(options.pop("item_checks", ()))

    def decode(values: dict[str, Any]) -> dict[str, Any]:
        """Decode field captures and apply the declaration's command converter."""
        values = convert_captures(
            values,
            converters,
        )
        return convert(values) if convert is not None else values

    command_converter = decode if converters else convert
    for verb in (
        "add",
        "remove",
    ):
        if isinstance(selected := options.get(verb), tuple):
            if optional.isdisjoint(selected):
                options[verb] = arguments(*(captures[name] for name in selected))
            else:
                # A skipped argument must also skip the whitespace before it.
                # prompt_toolkit requires plain groups here.
                options[verb] = CommandMeta(
                    pattern="".join(
                        rf"(\s+ ({captures[name]}))?"
                        if name in optional
                        else rf"\s+ ({captures[name]})"
                        for name in selected
                    ),
                    convert=command_converter,
                    pattern_includes_separator=True,
                )

    return struct(
        model,
        convert=command_converter,
        item_checks=tuple(checks),
        **options,
    )


def struct(
    model: StructType,
    *,
    aliases: tuple[str, ...] = (),
    add: CommonCommand = None,
    remove: CommonCommand = None,
    apply: bool = False,
    listed: bool = True,
    convert: CaptureConverter | None = None,
    commands: Mapping[str | CommandKey, CommandMeta] | None = None,
    unique: str | tuple[str, ...] | None = None,
    item_checks: tuple[ItemCheck | Reference, ...] = (),
    collection_checks: tuple[CollectionCheck, ...] = (),
    removal_checks: tuple[ItemCheck, ...] = (),
    list_columns: Mapping[str, Callable[[Any], str]] | None = None,
) -> StructMeta:
    """Declare REPL operations and lifecycle constraints for a stored type.

    Enable named add or name/index removal with `True`. A regex string
    supplies a different argument pattern. Both use the shared converter when
    provided. Pass a command object for command-specific hooks, or declare
    specialized verbs in `commands`. Enable named FST application with
    `apply=True` and provide its compiler at project assembly.

    A single field or a composite key can be unique across either a concrete
    type or a whole named union, depending on which type owns the declaration.
    """
    operations = {}
    for verb, declaration, default in (
        (
            "add",
            add,
            word_regex.format(argname="name"),
        ),
        (
            "remove",
            remove,
            word_or_index_arg,
        ),
    ):
        if declaration is None:
            continue
        operations[(verb,)] = (
            declaration
            if isinstance(declaration, CommandMeta)
            else CommandMeta(
                pattern=default if declaration is True else declaration,
                convert=convert,
            )
        )
    if listed:
        operations[("list",)] = CommandMeta()
    if commands is not None:
        operations.update(
            (
                (key,)
                if isinstance(
                    key,
                    str,
                )
                else key,
                command,
            )
            for key, command in commands.items()
        )
    if apply:
        operations[("apply",)] = CommandMeta(
            pattern=named_apply_args,
            convert=capture_converters(index=int),
        )

    if unique is not None:
        collection_checks = (
            partial(
                unique_by,
                struct_type=model,
                field=unique if isinstance(unique, str) else None,
                fields=unique if isinstance(unique, tuple) else None,
            ),
            *collection_checks,
        )
    return StructMeta(
        model=model,
        aliases=aliases,
        commands=operations,
        item_checks=item_checks,
        collection_checks=collection_checks,
        removal_checks=removal_checks,
        list_columns={} if list_columns is None else list_columns,
    )


def reference(
    target: StructType,
    *relations: FieldRelation,
    **fields: str,
) -> Reference:
    """Match keyword fields by equality, or give explicit collection relations."""
    return Reference(
        foreign_type=target,
        relations=(
            *relations,
            *(
                (
                    field,
                    target_field,
                    "single",
                )
                for field, target_field in fields.items()
            ),
        ),
    )
