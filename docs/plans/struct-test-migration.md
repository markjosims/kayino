# Handoff for the struct test migration

Migrate the test suite against the current working tree. Preserve ongoing user edits. Limit implementation to tests and JSONL fixtures. The pytest modules read the fixtures, and project save/load tests exercise the current serialized shape. This change requires no user data conversion. Rollback consists of reverting only this test migration.

## Rewrite compiler and normalization

- Replace MappingNorm, CdrewriteNorm and CdrewriteArgs with named Rewrite instances. Store them in Phonology.rewrite. Keep NormalizationSpec.steps as ordered rewrite names.
- Cover exactly one I/O pair with regex operators and named patterns on either side, using explicit inventory definitions. Cover multiple literal pairs with non-transitivity and longest-match cases. Assert ValueError at compile time for multiple pairs with an operator or named pattern on either I/O side. Contexts are separate fields.
- Preserve the original input, expected output, licensing status, error conditions, and order wherever the new contract supports them. Exercise the compiler and its real application path. Retain multiword, delimiter, ambiguity, Unicode and exclusion regressions at the layer that owns each behavior. Record any contract conflict explicitly.
- Use project state where normalization resolves references. Exercise report, sentence and word entry points. Keep failure injection specific to the intended input.

## Command, persistence, and morphology coverage

- Use current registered aliases and canonical parsed captures. Exercise typed apply on literal text and a corpus index, distinguish append from apply, and check rejection of unqualified apply. Verify the current registrations before asserting which structs support apply.
- Migrate append/pop and dependency transcripts to rewrite.mapping. Preserve state identity on rejection, exact surviving items, and existing Symbol union coverage.
- Exercise concrete Rewrite serialization with both mapping shapes and project save/load with named references. Retire obsolete prebuilt-only coverage. Migrate stale phonology keyword arguments in wildcard and sigma tests.
- Rule.value contains ordered rewrite names, as consumed by compile_markerstep. Migrate old mapping-marker fixtures accordingly. Preserve shared marker namespaces, validation failures, and marker ordering. Inspect the existing morphology application fixture and exercise applicable public paths.

## Acceptance

Use descriptive JSONL IDs for parameterized cases, type annotations and docstrings, and repository Ruff conventions. Run focused tests and the full suite with collection errors visible. Keep backend regressions observable and report their first actionable causes. Do not modify production code, introduce compatibility shims, or hide failures with skips, expected-failure marks, or weaker assertions.

## Validation on the migrated tree

The seven previous collection errors are resolved. The full run collected 384 tests, with 248 passing and 136 failing. All four compile-time rejection cases pass, covering regex operators and named patterns on each side of a multi-pair mapping. Grammar and persistence tests pass. A separate Pynini reference check reproduced all 57 expected outputs in the contextual, exclusion, and rewrite I/O fixtures using the original literal inputs. Ruff formatting and lint checks pass for all 12 changed Python modules.

| Failing tests | First actionable findings |
|---|---|
| 74 compiler and rewrite tests | Single-pair compilation indexes the mapping by its output. For multi-pair rules, the application path rejects the original whitespace-bearing input, and overlapping literal inputs can leave a lattice that fails string extraction even for a single word. |
| 23 sentence, report and filter tests | Several callers pass a phonology registry where normalization needs project state, or use obsolete keyword arguments. Single-pair compilation also blocks word-status assertions. |
| 4 registry command tests | Spec creation calls an unconfigured reference validator. Applying a rewrite rejects the compiler's list because the handler requires a tuple. |
| 35 morphology tests | Missing registrations block creation and dependency checks. Other cases expose affix validation accepting invalid payloads, rule compilation reaching the single-pair defect, suppletion returning a bare FST, and stage ordering looking up a marker object among stage names. |

Run the full check with `.venv/bin/python -m pytest -q`. The four rejection cases can be run independently with `.venv/bin/python -m pytest -q tests/core_test.py -k reject_expressions`.
