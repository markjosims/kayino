# Morphology unit test handoff

Write pytest tests and JSONL fixtures for the contracts below. Use this handoff
and the existing tests as the source of expected behavior. The owner is
implementing morphology separately. Keep that work out of your context while
designing the tests. When wiring the tests, use only the public signatures and
command syntax needed to call the feature. Keep production changes with the
owner and report any missing entry points or contract mismatches.

## Storage and names

- Adding a `Feature` appends the complete struct to its collection, preserving
  insertion order and the supplied values. Add two distinct features and verify
  the stored order and contents.
- A repeated feature name raises `DuplicateStructError` even when the supplied
  values differ. Names are case-sensitive, so case-only variants can coexist.
- All concrete `MarkerStep` types share a name namespace. Cover both same-type
  duplicates and collisions across types, with cases covering `Prefix`,
  `Suffix`, `Replace`, `Suppletion`, and `PrincipalPart`. Case-only variants
  can coexist. Use valid values and stages so the cases isolate name checking.

## Applying markers to words

Exercise word input and output through the application entry point.

| Marker | Value | Input | Expected |
| --- | --- | --- | --- |
| `Prefix` | `bar-` | `foo` | `bar-foo` |
| `Suffix` | `-bar` | `foo` | `foo-bar` |
| `Replace` | `("a", "b")` | `bab` | `bbb` |
| `Suppletion` | `bar` | `foo` and `baz` | `bar` for each |

`Replace` follows `MappingNorm` substitution semantics. Include an input with
multiple matches. Set up the token inventory for each valid example.

Exercise both `FeatureMarker` and `MultiFeatureMarker` with constituent steps
whose order changes the result. Stages run in their order in the `ProjectState`
stage array. Within a stage, steps run in `marker_names` order. For example,
use two prefixes in one stage, in an explicit name order, and a suppletion in
an earlier stage. Put the suppletion last in `marker_names` and assert that it
runs first and both prefixes appear in the expected order.

## Creation-time validation

- For both feature marker types, create a marker with declared feature/value
  pairs, then cover an unknown feature and a known feature with an undeclared
  value. For the multi-feature cases include a valid pair alongside the invalid
  pair. Check that rejection leaves the collection unchanged. No specific
  exception class was agreed for invalid feature/value pairs.
- Both feature marker types raise `StructNotFoundError` at creation when a
  name in `marker_names` is missing. Use valid feature/value pairs to isolate
  reference validation.
- Every marker step's string payload must compile to an FST using the same
  rules and project token inventory as `Pattern`. Cover successful creation
  with valid payloads and assert `FsaCompilationError` at creation for an OOV
  token, malformed regex, and another established Pattern compilation
  violation. Exercise all five marker types, including `PrincipalPart`.
  Test the two `Replace` strings independently, with the other string valid.
  Keep names, stages, and other fields valid in compilation rejection cases.

## Test conventions

- Exercise both the Python backend and the REPL. Follow
  [skeleton_test.py](../../tests/skeleton_test.py) for adding a concrete struct
  with `add`, inspecting its stored collection through `get_collection`, and
  checking `DuplicateStructError` across a stored union.
- Follow [registry_commands_test.py](../../tests/registry_commands_test.py)
  and [registry_commands.jsonl](../../tests/test_cases/registry_commands.jsonl)
  for command setup, `create_grammar`, and `repl_turn`. For rejected commands,
  verify the reported error and unchanged state. Check the exception directly
  at the backend entry point wherever a specific class is required.
- Use [core_test.py](../../tests/core_test.py) and
  [mapping_tests.jsonl](../../tests/test_cases/mapping_tests.jsonl) for
  string transformation precedents. Use
  [acceptor_test.py](../../tests/acceptor_test.py) and the JSONL fixtures it
  loads for concrete FST compilation cases. Assert the marker creation error
  at the struct boundary.
- Keep parameterized cases in `tests/test_cases/`, one JSON object per line
  with a descriptive `id`. Load them in the corresponding pytest module
  and use those IDs for parametrization. Follow `AGENTS.md` for annotations,
  docstrings, and trailing commas. Run Ruff format, Ruff format check, and the
  focused morphology pytest modules. Report any checks blocked by production
  interfaces still being implemented.

## Deferred coverage

Feature value append and pop, standalone `Stage` and marker-set tests, and
`PrincipalPart` application are deferred. Principal part application depends
on part-of-speech and lexicon support.
