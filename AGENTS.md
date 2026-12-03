# Repository instructions

Store parameterized test cases as JSONL fixtures in `tests/test_cases/`.
Use one case per line with a descriptive ID and load the fixtures from the
corresponding pytest module.

Add type annotations and informative docstrings to new or changed functions,
classes, and public interfaces. Document non-obvious contracts and decisions.

Use Ruff to format all Python code. Run `ruff format` before handing off Python
changes and use `ruff format --check` to verify formatting.
Use a trailing comma in Python calls with multiple arguments, function
signatures with multiple parameters, and list, dict, tuple, and set literals
with multiple elements or entries so Ruff puts each on its own line.
Omit the trailing comma for a single argument, parameter, element, or entry.
Keep the required comma in a one-element tuple, such as `(item,)`.

Declare stored struct unions with Python named type aliases (`type Symbol =
Token | Pattern`). Use `structname` for canonical lowercase struct names.
