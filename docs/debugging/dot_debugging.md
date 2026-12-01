## Overview

`.` does not seem to properly compile to sigma.

## Evidence

Filtering corpus with `.*` returns 0 hits.

## Reproducibility

- wildcard_test.py
- acceptor_test.py

## Debugging log

- Test id: "registry-symbol-table-dot-matches-one-inventory-token"
- Result: FAILS
- Case data:
     ```json
    {"layer":"fsa","id":"registry-symbol-table-dot-matches-one-inventory-token","inventory":["a","ŋ","ch"],"use_symbol_table":true,"pattern":".","candidates":["","a","ŋ","ch","ach","ŋŋ"],"expected":["a","ŋ","ch"]}
    ```
- `get_sigma` called: True
- `get_sigma` has:
    - Non-null symbol table
    - a, ŋ, ch in registry
    - sigma decodes to ["a","ŋ","ch"]
