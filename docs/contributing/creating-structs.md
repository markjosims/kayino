## Overview

Guide for adding a new struct or module of structs to Kayino.

## Definitions

- **Struct:** An class decorated with `attrs.frozen` that defines some data relavent to a particular
    domain of Kayino, e.g. the `NormStep` struct defines data for a single step of a text normalization
    pipeline, and `AudioRecord` defines a single audio snippet participating in a corpus.
    Each struct is associated with a `StructMeta` object that in turn aggregates several `CommandMeta`
    objects, each defining the command syntax, lifecycle hooks and data transformations for a given
    add, remove, mutation or list command on a particular struct.
- **Struct module:** Strictly speaking, a Python submodule where a category of structs are defined.
    Contains following files:
    - `models.py`: Definition of all structs and other data types declared in the struct module.
        Must be a *source*, i.e. it does not import any other code from within the struct module,
        and can be imported by any other code in the struct module.
    - `structs/*.py`: Defines the `StructMeta` for all structs in the current struct module. Minimally
        gives REPL command syntax for add, remove and list commands, and for mutation commands if applicable,
        along with defining hooks for validating any add/remove/mutation operations.
    - `struct_meta.py`: Imports all `StructMeta` objects from `structs/*.py` and exposes as a `structs` variable.
    - `hooks.py`: (Optional): defines any reusable hooks related to the domain logic for the current struct module,
        e.g. the Phonology struct module defines the `validate_pattern()` hook which ensures all relevant pattern
        strings for a given struct compile to an FSA.
    - `commands.py`: (Optional): defines any commands scoped to the current struct module that do not add, remove
        or mutate a specific struct, e.g. the `process` command from the Phonology module which applies a
        `NormalizationSpec` to an input string, or the `play` command from the Corpus module which plays an
        `AudioRecord`.

## Adding a struct module

1. Create a folder under `src/kayino/` with the name of the struct module
    and define all relevant structs in `models.py`
2. Define a `StructMeta` object in a dedicated file under 
    `src/kayino/$MODULE/structs/$STRUCT.py` for each struct.
3. Expose all `StructMeta` objects under `src/kayino/$MODULE/struct_meta.py`.
4. Define any special commands in `src/kayino/$MODULE/commands.py`.


## Defining `StructMeta`

