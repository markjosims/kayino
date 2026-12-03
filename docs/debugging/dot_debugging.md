---
date: 30 Nov 26
commit: cb1c0b0
tags:
- fst_compilation
- pattern_compilation
- symbol_table
---

## Overview

`.` does not seem to properly compile to sigma.

## Evidence

Filtering corpus with `.*` returns 0 hits.

## Reproducibility

- wildcard_test.py
- acceptor_test.py

## Debugging log

- Test function: `test_dot_fsa_language`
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
- `pattern_out` (defined in test funct) has `['\x01', '\x02', '\x03']`
    - pattern has symbol 97 for `a`, not the symbol table index!!!
        - identified using `Fst.draw()`
    - thought might be issue of symbol table mutability -> removed LRU caches -> still failing!
    - is symbol table even being passed???
    - Found the issue!

## Root cause

```python
    if token is RegexSymbols.DOT.value:
        return get_sigma(
            registry=registry,
            use_symbol_table=sym_table is None, # <- should be `is not None` !!!
        )
```

Wrongly formatted boolean led to incorrect symbol table usage.
