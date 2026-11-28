# TNLP-44 implementation handoff · Token, Text, and tokenization

## Current implementation plan

Migrate Token, Text, and tokenization in place through the installed `kayino` entry point. The first milestone demonstrates ownership of shared behavior. The original handoff and inline review are archived below for context. This section supersedes their staging, parser, and tokenizer instructions.

### 1. Establish the behavior to preserve

Trace the existing prompt-toolkit grammar, the current add path (`build_struct`, `register_struct`, and registry validation), and `acceptor.tokenize_str`. Use the pre-skeleton implementation at `23c039f` as the reference for tokenization, including whitespace, operators, punctuation, preprocessing and OOV output. Run the relevant tests on the working checkout and record failing test IDs. The original full-suite baseline was 227 passed and 12 failed. The prototype's private parser and matcher tests describe that prototype; reconcile their expectations with the accepted behavior.

### 2. Move phonology code and update its callers

Move the existing `acceptor.py` and normalization `core.py` under `phonology/`. Limit edits to imports, registry access, and wiring. Resolve a stored Text to its string at the command boundary. Both that string and a literal input go through the existing `tokenize_str` and rendering path. Retire the prototype matching loop. Algorithm changes, including literal punctuation handling, require a separate decision.

### 3. Give the engine the complete insertion operation

- Each stored type belongs to exactly one registry. At assembly, derive the ownership map from the registries' typed collection fields. Index a union alias and its members using `typing.get_args(alias.__value__)`. Token and Pattern resolve to the phonology Symbol collection; Text resolves to the corpus Text collection. Share resolution between reads, writes, and validators.
- Use `type Symbol = Token | Pattern` from the start. Reuse the existing Pattern data class as the skeleton's placeholder union member. Token is the only Symbol member with skeleton operations. Union membership supplies storage information; the domain's explicit registrations determine available commands.
- Let a direct Python caller supply the concrete type, constructor data, and project state. The domain registration identifies the owning registry once. The common engine constructs the item, runs item checks, inserts it into the correct ordered collection, validates the candidate, and returns the new state only on success. Reuse the existing registry writer. A duplicate text surface remains legal.
- Each hook can read the whole project. Bind keyword arguments identifying the **registry** and **struct type** it inspects. Bind a registry name or selector that resolves against the state being validated; capturing an immutable registry instance at registration time would validate stale data after the first edit.
- Bind uniqueness of `string` once at Symbol scope, over all its members. A struct-specific file supplies its model, syntax, success message, and the applicable validation hooks, such as a reusable nonempty-string check. The engine owns collection lookup, tuple insertion, and nested state replacement.
- The verb determines whether a macro type is a valid target. Add constructs concrete types such as Token and Text. A union such as Symbol cannot be constructed. List and remove can target either Symbol or Token: a Token query selects only Token members, and a removal still identifies one stored object. Apply that distinction to the shared lookup contract; the skeleton milestone introduces only the add operation.

### 4. Compose the existing REPL in place

Use the existing prompt-toolkit compiler and parser. The shared grammar owns verb templates. Reusable argword forms accept `{argname}`; the domain command binds the field and chooses the converter. Parse once and pass typed kwargs to the selected handler. A single add handler invokes the same backend entry point available to Python. Keep standalone tokenize syntax with its command. Retire the prototype grammar and separate prompt as their live paths converge. Git is the rollback path for this alpha migration.

### Review demonstration

1. Through `kayino`, add tokens `c`, `ch`, and `a`, then add the text `chax`. Trace both insertions to the same registry writer. Show that adding `ch` again is rejected and leaves the prior state usable. Repeat the duplicate check through the Python API.
2. Run `tokenize chax` and `tkz 0`. Trace both to the moved `tokenize_str`. Compare literal and indexed results, unquoted multiword input, and an operator-bearing string against existing behavior. Check that the acceptor/FSA tests and other live commands acquire no new regressions.
3. Open the Text struct file. A reviewer should be able to read its syntax, rules, and response without encountering a collection lookup, tuple insertion, nested `evolve`, or parser implementation. Locate the one Symbol uniqueness binding and the shared query helper used to find its collection.
4. Round-trip populated project state through JSON, compare full-suite failure IDs, and stop for review. Word/FSA licensing remains required for closing TNLP-44; TNLP-43 is revisited after this milestone.

## Archived handoff and subagent review

<details>
<summary>Original instructions and inline review, retained for the decision history</summary>

Implement the first milestone of [the migration worksheet](tnlp-44-migration-questions.md#decisions-after-review). The review question is whether two domains can supply their own command syntax and rules, use one shared struct operation, and work together through a command callable from Python and the REPL. Build enough of the proposed layout to demonstrate that path. Stop there for review.

## Deliverable

Starting with empty project state, a developer can run this session. The right column describes observable results. Wording and styling belong to the domain command.

| Input | Expected result |
| --- | --- |
| `add tok c`, then `add tok ch`, then `add tok a` | Three distinct inventory entries in insertion order |
| `add text chax` | One corpus record at index 0 containing `chax`, with the existing Text provenance defaults |
| `tokenize chax` | Three units in order: known `ch`, known `a`, unknown `x` |
| `tkz 0` | Same units and rendering as the literal command, using corpus record 0 |
| `add tok ch` | Readable duplicate error. The inventory still contains three entries |
| `tkz 1` | Readable missing-text error. A subsequent `tkz 0` still works |

**Staging choice for this handoff.** Run the skeleton with `python -m kayino.app` in the project environment. Keep the installed `kayino` command available for the existing application during this milestone. This gives the maintainer a way to compare the two on one checkout without a feature flag or command fallback. Switching the default belongs to the wider migration. The alpha compatibility decision permits moving internal modules; it does not require migrating old JSON or preserving historical import paths.

## Trace the existing path first

- `src/kayino/__init__.py` currently imports the interactive app at module load. In `repl/app.py`, the prompt obtains a line and calls `repl_turn`. In `repl/commands.py`, that function parses the line and selects a verb handler. Keep the prompt usable and the new turn function callable without a terminal. Make the old prompt import lazy if needed to keep backend imports independent.
- In `repl/grammar.py`, inspect the `Token` and `Text` add patterns, tokenize alternatives, capture conversions and `tkz` alias. In `repl/commands.py`, follow `handle_add`, `_retrieve_text`, `handle_tokenize` and `_tokenize_inner`. The existing text lookup uses zero-based positions. Today `ReplState.texts` and `Registry.Symbol` live in different places; sending both insertions to the existing registry writer cannot populate the new corpus correctly.
- In `structs.py`, trace `build_struct → register_struct → validate_structs_in_registry`. The uniqueness check already accepts a collection and field. In `acceptor.py`, trace `tokenize_str` and `_symbol_regex`. That tokenizer also recognizes pattern-language operators, and interpolates inventory strings into a regex. Those two details matter when extracting literal inventory tokenization.

## Implementation sequence

### 1. Give the two collections owners

Place the existing Token and Text model definitions under `phonology/models.py` and `corpus/models.py`, respectively. Reuse their fields and defaults. Keep a single class identity for each while the old path still imports them. Give `Phonology` an ordered symbol collection containing tokens for now. Give `Corpus` an ordered text collection. Keep index zero as the first stored text and allow two records with identical contents.

Put the aggregate `ProjectState` outside `repl/`. It holds phonology and corpus; the prompt and direct Python callers use the same state. Use the repository’s frozen attrs and tuple conventions so a failed edit cannot mutate an older state. Its data fields should round-trip together through the existing attrs/cattrs JSON approach. A fixture with real Token and Text values is sufficient for this milestone. Save/load commands and old-format conversion can wait.

### 2. Exercise one shared write operation

Implement insertion in `structs/engine.py`. A direct Python caller supplies the operation for a struct, its parsed constructor fields, and the project state. The engine constructs the object, produces a candidate with that object appended to the owning collection, runs the registered checks, and returns the candidate only on success. The backend raises an intelligible domain error on rejection. It can be imported and called without a grammar, prompt, or response formatter.

Let `phonology/structs/token.py` and `corpus/structs/text.py` show what adding each struct accepts, which backend operation it uses, and how success is reported. The symbol collection binds the reusable uniqueness check to `string` with a curried callable (a partial is sufficient). Keep the check implementation in `structs/add_hooks.py`. Text does not acquire a uniqueness rule. Give each domain a small `hooks.py` assembling its registrations. The engine should have no Token/Text cases; any per-domain collection access it needs comes from the registration. Model only the hooks actually called by these two additions.

**Python package transition.** The legacy module `kayino/structs.py` and new package `kayino/structs/` occupy the same import name. Move the old implementation when introducing the package and update its live callers or re-export the names they still use. Verify the old imports in that change. Leaving both in place and relying on import resolution can break the existing app before a single command runs.

### 3. Implement the phonology operation and its REPL adapter

Expose `tokenize` in `phonology/core.py`. Given text and the inventory, return ordered tokenization results that distinguish known tokens from unmatched characters. Reuse the existing representation for OOV results where it fits. An OOV result is transient; the inventory still contains only registered tokens. Read the string from a stored Text before invoking the same tokenizer. The core function should have no knowledge of corpus indices, command aliases, or prompt-toolkit styles.

Reuse the ordinary-text matching behavior of `tokenize_str` where possible. Match inventory surfaces literally, prefer the longest at a position, retain unmatched characters as OOV, and preserve the current universal input preprocessing conventions. Check an empty inventory, empty input, and a token containing regex punctuation. Take care with an empty inventory or token surface when constructing a matcher; reject empty inventory entries on add. Keep expression parsing and FSA operator recognition in the existing acceptor path. If sharing a helper would change how patterns compile, extract only the common literal matching logic.

Register the tokenize command with phonology. Its adapter accepts either `text` or a parsed `index`, retrieves a corpus record when needed, calls the core function, and formats the result using the existing token/OOV styles and separators. A lookup outside the collection returns a domain error. Tokenization never writes project state.

### 4. Compose and dispatch through the actual prompt

- `kayino/app.py` assembles the phonology and corpus registrations and starts the REPL. Let both domains contribute leaves under `add`. Detect duplicate command paths or aliases at assembly time so combining registrations cannot silently discard one.
- `repl/grammar.py` builds the skeleton grammar from those registrations. The shared grammar owns the `add STRUCT …` shape. The struct files supply aliases, argument patterns and conversions. Reuse the current named-capture approach in `repl/argwords.py` and `repl/parse_hooks.py` for the captures actually needed. Keep the old app’s grammar available while it still has callers.
- A bare nonnegative integer after `tokenize` selects a stored text. A quoted numeric string such as `tkz "0"` selects literal text. Accept ordinary unquoted text and quoted strings with spaces. Make captures unambiguous before dispatch. `tkz 0` should deliver the integer index alone to the handler.
- `repl/engine.py` owns the turn and input loop. Parse once and send the selected handler its typed kwargs and state. Use one add handler for both domains. Let domain code supply its success message. The command boundary translates parse failures and expected domain errors into a response with the original state. Keep unexpected programming errors visible during development.
- Keep the imports pointing in one direction: the app imports domain registrations; shared grammar and struct engines consume what they receive. A domain struct file may import reusable capture and validation helpers. A shared engine must work without importing either domain’s hook inventory.

## Verification and handoff

1. Record the baseline on the implementation checkout with `.venv/bin/python -m pytest -q --tb=line`. At planning revision `23c039f`, the suite had **227 passed, 12 failed**, across acceptor, core mapping, grammar and serialization tests. Compare failing test IDs before and after; an unchanged count can conceal a new regression.
2. Add focused tests for the transcript above. Exercise the composed grammar and real `repl_turn`, keeping each returned state for the next turn. Also distinguish `tkz 0` from `tkz "0"`, check literal punctuation and longest-match behavior, and verify a rejected command leaves the previous state usable.
3. Exercise both domain insertions through the Python backend with no terminal. Verify the duplicate-symbol rule there too, and verify duplicate text contents remain legal. Check that tokenizing a stored text and its literal string yields equivalent results. Round-trip a populated project state through JSON and check text order and provenance.
4. Run the focused tests, repeat the full-suite comparison, and launch `.venv/bin/python -m kayino.app` for one manual run of the transcript. Check that known/OOV output is distinguishable in the actual prompt. Smoke-test the existing `kayino` entry point after moving any shared modules.
5. In the handoff, identify the two struct-specific files, the one backend add path they share, the tokenizer entry point, and the tests proving both happy and rejected turns. Report the launch command and any changed baseline failures.

Finish at the Token/Text demonstration. Pattern operations, words and FSA licensing are later TNLP-44 acceptance work. The maintainer will revisit TNLP-43 after reviewing this skeleton. Defer remove/update/append/pop, morphology, pipeline exports and a general hook framework until their own implementation stages.

## Review notes and revision to the implementation approach

The first implementation demonstrated the requested transcript, but my interpretation favored getting the two domains through a narrow working path over demonstrating the intended refactor. That produced parallel infrastructure and per-struct plumbing where the goal was to make shared behavior easier to reuse. The inline review changes the implementation approach below; it does not expand this milestone to the later operations.

### Registry ownership and the shared add path

- I read “per-domain collection access comes from the registration” as permission to register a separate `append(state, item)` function for each struct. That duplicated tuple insertion and `evolve`, obscured the common add operation, and used `append` for the wrong concept. **Add** inserts a struct into a registry; **append** changes a collection inside an existing struct. The shared struct engine should own the ordinary add and candidate-state construction. Domain files should supply their model, syntax, and relevant hooks, not repeat the insertion algorithm.
- I used ad hoc collection names and passed a collection directly to `unique_by`. My reasoning was to keep the check independent of state shape, and the original handoff explicitly described a collection-taking check. Your comments clarify that consistency with registry-oriented hooks and type-to-collection lookup matters more here. I agree: have registry-level validation receive the candidate registry/state and resolve the relevant collection using the same shared mapping as add. Bind the field with a partial. Keep item validation and registry validation distinct, and keep both in the backend; the REPL only calls the backend and translates expected errors. The current checks actually run in `structs/engine.py`, not in the REPL, but the relationship and types were insufficiently clear.
- Use a consistent type-to-registry-key convention rather than unrelated field names and per-struct accessors. The existing `StructType.__name__` convention is a reasonable starting point. It must also explicitly account for a subtype such as `Token` belonging to the shared `Symbol` collection, while `Text` belongs to its own collection and domains own separate registries. Centralize that resolution; don't infer a unique collection from a subtype name alone. Keep the representation compatible with immutable candidate state, duplicate text contents, and JSON round-tripping. The exact representation should be resolved in the implementation against these constraints rather than introducing a general registry framework in advance.
    - markjos: The original app handled this using `typing.getargs` and typing aliases to handle union types, the refactor should keep the original pattern
- My use of `AddOperation` as an unannotated-at-the-boundary `object` made a concrete registration look like an enum or arbitrary object. It is currently a data object containing a model, an insertion callback, and checks; it is not an enum. Replace the per-struct insertion callback with shared logic, use precise types and keyword arguments, and document the remaining registration contract and hook inputs. Do not add hooks for later operations merely to anticipate them.

### Tokenization and existing domain code

- I interpreted the warning about regex operators and unescaped inventory surfaces as a reason to write a separate matching loop. I did not disagree with the purpose of `tokenize_str`; I failed to reuse its ordinary-text behavior and explain the difference. Your concern is justified: two tokenizers can drift. Trace the current `tokenize_str` path and extract or reuse shared literal matching rather than maintaining a second algorithm. Preserve its universal preprocessing and ordinary-text behavior, while ensuring the new literal path escapes punctuation, chooses the longest inventory match, handles empty input/inventory, and emits transient OOV characters. Keep pattern-language operators and FSA compilation behavior in the expression path; regression-test that extraction does not change it. If an existing ordinary-text behavior conflicts with a required literal case, document the distinction and test it explicitly.
- I left `acceptor.py` and the existing `core.py` at the top level because I treated moving them as outside the skeleton and prioritized keeping the old app working. The worksheet describes them as phonology-owned, and this milestone is a refactor demonstration. Revisit their placement as part of the implementation, move the relevant existing code into the phonology domain coherently, and update live callers. Keep the legacy entry point working for the staged comparison; historical import compatibility is not itself required. Avoid copying those modules into parallel implementations.
    - markjos: `acceptor.py` is already well defined and tested, the refactor should use it with as little changes as possible.

### Grammar, argument building blocks, and dispatch

- I kept the old grammar in place and appended a separate Python `re`-based `SkeletonGrammar` class. That preserves the old app, but it does not demonstrate the intended generic prompt-toolkit grammar and makes the new grammar an additional parser. Your preference for functions around the existing prompt-toolkit compiled grammar is a better fit. Preserve the old grammar for its existing callers during the staged comparison, while making the skeleton's composition and parsing genuinely registration-driven, using prompt-toolkit and functions rather than a new stateful grammar class. Keep duplicate path/alias detection and parse once before dispatch.
- The `conversions` dictionaries in my implementation play the role of the existing argword parse hooks: after a named capture matches, they turn its string into a typed value or remove quotes. They are not `argparse` hooks. Reuse the existing capture-conversion pattern where it fits, document when conversions run and how captures become handler keyword arguments, and keep `tkz 0` distinct from `tkz "0"` before dispatch.
- I hard-coded capture names in `STRING` and `TEXT`, and placed a complete tokenize-specific alternative in `argwords.py`. That misses the reason for the original argname/argword convention: different syntactic forms can target the same struct field. I agree with reusable templates containing `{argname}`, formatted by the consumer; keep their names clear about the form they match. Compose the tokenize-specific alternatives in the tokenize command definition, not in the shared building-block module. Check named-capture collisions under the chosen prompt-toolkit grammar.
- My generic `Command` represents a standalone command such as tokenize, outside the struct-operation command tree; `AddCommand` represents an add leaf. Name and document these roles transparently, with concrete types, detailed docstrings, and descriptive handlers such as `handle_tokenize`. Prefer keyword arguments in registrations. A domain struct file should reveal its command syntax, backend rules, and success response without requiring the reader to reverse-engineer the REPL engine.

### Verification after revision

Retain the existing transcript, backend, tokenization, rejection, serialization, and entry-point checks. Add focused proof that type-to-collection resolution puts Token in the shared Symbol collection and Text in its corpus collection, that backend registry checks work without a REPL, and that common add logic is shared without domain-specific insertion callbacks. Compare the full-suite failing IDs against the recorded baseline, and exercise expression/FSA tokenization when extracting shared matching. The inline comments are review input; they are not authorization to implement these changes in this documentation-only pass.

</details>
