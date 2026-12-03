"""Shared REPL tables and Unicode labels."""

from collections.abc import Sequence

from prompt_toolkit.formatted_text import ANSI, FormattedText, to_formatted_text
from rich.console import Console
from rich.table import Table


def _rich_table(
    title: str,
    cols: Sequence[str],
    rows: Sequence[Sequence[str]],
) -> FormattedText:
    """Render the existing Rich table as prompt-toolkit text fragments."""
    console = Console(markup=False)
    with console.capture() as capture:
        table = Table(title=title)
        for col in cols:
            table.add_column(col)
        for row in rows:
            table.add_row(*row)
        console.print(table)

    formatted = to_formatted_text(ANSI(capture.get()))
    return formatted


def _unicode_point(char: str) -> str:
    """Format one character as a Unicode code point label."""
    code_point = ord(char)
    return f"U+{code_point:04X}"


def _all_unicode_points(text: str) -> str:
    """Join the code point labels for a string in character order."""
    return " ".join(
        map(
            _unicode_point,
            text,
        )
    )
