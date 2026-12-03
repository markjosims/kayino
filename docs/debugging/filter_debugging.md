---
date: 1 Dec 26
commit: 2ffb735
tags:
- fst_compilation
- fsa_intersection
- corpus_command
---

## Overview

`filter` not working on corpus even after symbol table fix.

## Evidence

Corpus filter tests file.

## Reproducibility

- wildcard_test.py
- normalization_test.py

## Debugging log

- Test function: `test_sentence_repl`
- Test id: "corpus-filter-matches-normalized-words-in-record-order"
- Result: FAILS
- Case data: 
    ```python
    {"id":"corpus-filter-matches-normalized-words-in-record-order","command":"filter <Word>","expected":"é\né"}
    ```

## Resolution

- Mistakenly passed `NormalizedWord` struct to `intersect_pattern` => fixed to pass `NormalizedWord.word`.
