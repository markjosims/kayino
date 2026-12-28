"""Compose domain command patterns and parse a REPL turn once."""

import re

from prompt_toolkit.contrib.regular_languages.compiler import _CompiledGrammar, compile
from pyarrow import StructType

from kayino.models import CommandKey, CommandMeta, StructMeta
from kayino.project import commands, structs
from kayino.structs.names import structname

_STRUCT_VERBS = {
    "add": "add|a",
    "remove": "remove|rm",
    "list": "l(ist)?",
    "update": "up(date)?",
    "append": "app(end)?",
    "pop": "p(op)?",
    "apply": "app(ly)?",
}
_STRUCT_ALIASES: dict[StructType, set[str, ...]] = {}
for meta in structs:
    _STRUCT_ALIASES[meta.model] = set(
        meta.aliases + tuple(map(str.lower, meta.aliases))
    )


def _command_pattern(
    key: CommandKey,
    command: CommandMeta,
    meta: StructMeta | None,
) -> str:
    """Supply the common verb and struct captures when syntax is shared."""
    if meta is None or len(key) != 1 or key[0] not in _STRUCT_VERBS:
        return command.pattern
    names = dict.fromkeys((structname(meta.model), *_STRUCT_ALIASES[meta.model]))
    aliases = "|".join(
        map(
            re.escape,
            names,
        )
    )
    fields = rf"\s+ {command.pattern}" if command.pattern else ""
    return rf"(?P<verb>{_STRUCT_VERBS[key[0]]}) \s+ (?P<struct>{aliases}){fields}"


def _command_entries() -> tuple[tuple[CommandKey, CommandMeta, StructMeta | None], ...]:
    """Collect all explicitly enabled commands in grammar precedence order."""
    return (
        *(
            (key, command, meta)
            for meta in structs
            for key, command in meta.commands.items()
        ),
        *((key, command, None) for key, command in commands.items()),
    )


_ENTRIES = _command_entries()


def create_grammar() -> _CompiledGrammar:
    """Compile all declarations with a branch capture for precise dispatch."""
    return compile(
        "|".join(
            rf"(?P<command_{index}>{_command_pattern(key, command, meta)})"
            for index, (key, command, meta) in enumerate(_ENTRIES)
        )
    )


def parse_invocation(
    user_response: str,
    grammar: _CompiledGrammar,
) -> tuple[dict, CommandMeta, StructMeta | None] | None:
    """Select a command and apply its local capture converter."""
    match = grammar.match(user_response.strip())
    if match is None:
        return None
    captures = {part.varname: part.value for part in match.variables()}
    branch = next(name for name in captures if name.startswith("command_"))
    key, command, meta = _ENTRIES[int(branch.removeprefix("command_"))]
    del captures[branch]
    if "struct" in captures and meta is not None:
        captures["struct"] = structname(meta.model)
    captures["verb"] = key[0]
    if len(key) > 1:
        captures["subverb"] = key[1]
    if command.convert is not None:
        captures = command.convert(captures)
    return captures, command, meta


def parse_command(
    user_response: str,
    grammar: _CompiledGrammar,
) -> dict | None:
    """Return the parsed command captures for grammar and completion clients."""
    invocation = parse_invocation(
        user_response,
        grammar,
    )
    return invocation[0] if invocation is not None else None
