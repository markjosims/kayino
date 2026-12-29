# Adding a struct

Define the frozen attrs class and its declaration in the domain's
`models.py`. Use attrs validators for rules that depend on the instance.
Include the type in the domain's ordered declarations so `project.py`
can collect its REPL metadata and create its storage field.

A declaration can use `@struct_options` for command availability and
collection rules. Put field-local options in `Annotated` metadata. This
example captures a stage name and gives the stage collection a unique name.

```python
@struct_options(
    aliases=("Stage",),
    add=True,
    remove=True,
    convert=capture_converters(index=int),
    unique="name",
)
@frozen
class Stage:
    """A named position in marker application order."""

    name: str = truthy_value
    description: str | None = None
```

`add=True` takes a name, and `remove=True` accepts a name or an index. Listing
is enabled by default. Omit `add` or `remove` when the operation is
unavailable. Use field names in a tuple to build an argument pattern from
`Capture` annotations. Use `CommandMeta` when a command needs custom syntax,
handler logic, or feedback. The REPL derives the canonical name with
`structname` and accepts declared aliases.

Enable named FST application with `apply=True`. The model declares the
command, and the domain compiler module supplies the corresponding function
in its `apply_compilers` mapping.

Use `reference()` in a field annotation or as an item check. For scalar
references, use the local field as a keyword and the target field as its
value. A scalar field typed with `None` can omit its reference. When the
REPL accepts a collection index, bind `resolve_reference_index()` to the
same reference to store the stable ID. A relation with kind `"array"` or
`"map"` describes collection fields.
`FsaValue()` marks an expression that must compile with the project's
symbol inventory. Project assembly binds the named FST handlers and
project-dependent checks after the models have loaded.

Use a named alias such as `type Symbol = Token | Pattern` when concrete
structs share a collection. Put shared rules in the union's `struct()`
declaration. The project gives the union one ordered tuple and registers
commands for each declared concrete type. Runtime fields are flat on
`ProjectState`. Project settings such as `active_spec` are declared in
`_PROJECT_FIELDS`. The JSON codec groups collection fields under their
existing section names for compatibility with saved projects.
