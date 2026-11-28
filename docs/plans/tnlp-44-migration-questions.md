# TNLP-44 migration questions

## What should feel different when TNLP-44 is done?

### 1. If you came back to Kayino six months after the migration, what would you expect to find easier to understand?

**Answer:** What is all the shared data and logic for a single struct. I should be able to look at `phonology/structs/norm_step.py` and from the hooks there get a clear idea of what are the operations and REPL surface area for that struct without knowing anything about the code in `repl/` or `structs/`

### 2. What change is awkward to make today that you’d use as the first real test of the new architecture?

**Answer:** Today adding a new struct operation requires adding (1) a regex template in `grammar.py` (2) a handler in `commands.py` and (3) potentially registry lifecycle hooks in `structs.py`. If I could add an `update pattern` command by just editing `phonology/structs/patterns.py` and have the backend+frontend consumers just work, that'd be perfect.

### 3. Who do you most want the new structure to make sense to: you as maintainer, someone porting parC code, or a linguist learning how Kayino works?

**Answer:** Maintainer + parC port. The idea is by making the struct+repl logic cross-domain, I can add the morphology code with as little migration effort as possible.

### 4. What, if anything, should a linguist using the REPL notice when TNLP-44 lands?

**Answer:** Too far afield. This tool is WAAAY in alpha right now, the linguists will have to wait.

### 5. Which parts of the package layout in the issue are decisions you’ve already made, and which are sketches we should feel free to revise?

**Answer:** I feel pretty good about the struct + REPL hook layout I've defined, but one thing that remains is the `handle_{verb}` logic currently in `commands.py`. I haven't thought through how that logic is best split up across my proposed modules.

## What does each domain own?

### 6. When you say `Phonology`, what concept should that name convey to a linguist opening a Kayino project?

**Answer:** This is a bit tongue-in-cheek: phonology here means mainly text normalization and tokenization. The idea is text normalization resembles surface -> underlying transformations analagously. Also Patterns allow for grouping graphemes into natural classes &domains like syllable, onset cluster, etc. as part of the text norm process -> strengthening the analogy.

### 7. Where do you draw the boundary between `phonology` and `corpus` when an operation involves both, such as applying a normalization spec to stored text?

**Answer:** Any hook can access state for any submodule. See the state logic described in #20.

### 8. Where should the results of that operation live, and which part of Kayino should be able to change them?

**Answer:** Normalized text outputs are exported to a separate file, for now let's not have a concept of raw & normalized text living in the same Corpus, but rather view normalization as a process the yields a new corpus that stores a hash of the pipeline that produced it.

### 9. How closely should Kayino’s domain boundaries follow parC’s existing organization? Where do you already see a reason for them to differ?

**Answer:** Kayino already implements the pattern+inventory concept of parC, so we won't duplicate that. I expect the morphology modules (feature, markers, multimarkers, paradigms) etc. to persist as concepts, with the main change being to make them as flat as possible to simplify relations.

### 10. What would you want `corpus` to demonstrate by the end of this migration so you’d feel confident adding `morphology` later?

**Answer:** I can define a table of words per part of speech, and Kayino will require me to either match each word to an FSA that licenses its phonotactic shape or manually override the word as phonotactically irregular.

## How should the code read?

### 11. If I asked you “what can I do with a `Pattern`?”, which file would you expect to open first, and how much of the answer should be there?

**Answer:** `phonology/structs/pattern.py`. It should have a user-facing docstr explaining the gestalt and purpose of the struct, REPL surface area, data hooks etc. `phonology/models.py` would be the second place to check, but the information of `pattern.py` ought to be rich enough that the data contract itself could be easily inferred.

### 12. If I instead asked “what happens whenever *any* struct is removed?”, where would you want to trace that behavior?

**Answer:** `structs/engine.py`. That gives the surface area showing where dependencies are checked and the registry state is mutated using `evolve`.

### 13. Which parts of a struct’s REPL syntax belong alongside its model and domain rules, and which should belong to the REPL as a whole?

**Answer:** The base command structures are `add|remove struct {...data}` and `append|pop|update struct {field} {...data}`. The struct-specific file e.g. `phonology/structs/pattern.py` defines what goes in `{...data}` and `{...field}`. Some structs have a simple enough data layout that `{field}` is not necessary, e.g. `MappingNorm` defines a single `append|pop` subverb. That should also be clear from the struct-specific file.

### 14. In the proposed `phonology/hooks.py`, do you picture a human-readable inventory of everything phonology supports, or a small module that just assembles definitions owned elsewhere?

**Answer:** Small module, human-readable interface should go in the README.

### 15. How closely should the internal layouts of `phonology` and `corpus` resemble each other when one domain has many struct types and the other starts with only `Text`?

**Answer:** Let's stick with the same schema for now, I'd rather not proliferate module structures.

## How should the pieces fit together?

### 16. Walk me through adding a new struct after the migration. Which files would you expect to touch, and which would surprise you?

**Answer:** `repl/engine.py` owns the input loop, `repl/grammar.py` is called to parse the input string, which calls e.g. `phonology/hooks.py` that in turn imports from `phonology/structs/pattern.py`. `pattern.py` in turn imports helpers from `repl/argwords.py` for defining the regex for the value field, `repl/parse_hooks.py` for converting the regex match to python data, `structs/add_hooks.py` for validating the uniqueness of the `string` field, and `pattern.py` defines a custom hook that imports `phonology/acceptor.py` (note the file has moved) and uses the `fsa` function to validate pattern compilation. Then returns a string, state tuple where it the command success string "Pattern <Pattern> added successfully...". For now let's not try to consolidate the status string logic but have each struct+command write its own string.

### 17. Now imagine adding a new operation that applies to several existing structs. Where would you expect most of that work to happen?

**Answer:** Let's say for now that no command will ever edit multiple structs, to safeguard my sanity. But a command like `oov token` right now needs to read over all `Text` structs. I can imagine a special module `corpus/commands/oov.py` that defines a non-struct-specific command that uses struct readers in `structs/query.py`, normalizers from `phonology/core.py` and adds a special command hook to `corpus/hooks.py` so it's exposed to `repl/` and `structs/` consumers.

### 18. What should the shared struct engine know about a domain in order to operate on it?

**Answer:** It needs to be able to access a set of hooks for that struct:
    - At insertion time:
        - Validation hooks to ensure (1) struct-specific data is valid (e.g. a pattern compiles, a map has no duplicate intas) and (2) registry-level data will be valid with the new struct (e.g. no collision with unique fields in existing structs) 
            - These hooks raise an error on invalidation, but do not transform any data
        - Construction hooks for preparing data that mutate the kwargs passed to the constructor: none exist yet but I want this to be an option
            - These hooks input struct kwargs and output mutated kwargs
    - At modification time:
        - Call same struct+registry validation hooks from insertion
        - Data transformation hook keyed to the modification subverb that I/O struct kwargs
    - At removal time:
        - Dependency resolution hooks to ensure we're popping a leaf node: through error, no data mutated
        - Call same registry-level validation hooks from insertion

### 19. When you use the word *hook*, what do you envision the domain author writing: a function with a defined job, a declaration that selects reusable behavior, or some of each?

**Answer:** Curried functions imported from `struct/*_hooks.py` and custom in-line functions, no declarations. The current model in `structs.py` is in this spirit.

### 20. When a domain has a genuinely unusual rule, how would you like it to express that rule without making the common path harder to follow?

**Answer:** One example that comes to mind is the feature marking behavior for a paradigm in parC. A paradigm needs to know what features a part of speech can mark, and whether those are covered by the paradigm's own set of markers, and if there are any gaps or duplicates. If we pass a `ReplState` that contains all Corpus/Phonology/Morphology/... registries under one roof, then the struct-specific hooks can decide when they need state from a different registry vs. just their own and pass the data along respectively to their consumers. Do you have any other unusual rules in mind?

## How should the application behave as a whole?

### 21. If a Python caller uses Kayino without starting the REPL, what should they be able to do through the backend directly?

**Answer:** The add/remove/mutate functions from `structs/` expose the same functionality, plus each registry has certain public APIs like `phonology.{fsa|normalize|intersect}` or `morphology.{inflect|parse|search}`.

### 22. What should the application entry point actually decide when it brings `phonology`, `corpus`, and the REPL together?

**Answer:** Ideally it just loads hook registries from each submodule and passes them to `repl_turn`. Each hook registry should define a command tree decorated with regex parsers where each leaf node has a function that inputs (user_response: str, state) and returns (system_response, state), then AFAICT we can just take a union of those registries (e.g. assuming they're some dict-related structure) and pass that.

### 23. How do you picture the state of an open Kayino project once `Registry` becomes `Phonology` and corpus data has its own home?

**Answer:** Let's keep a single JSON file over the whole state for now and worry about submodule-specific state tracking later.

### 24. Which choices belong to an interactive session, and which belong to the language project a user saves and reopens?

**Answer:** All in one state for now, with read/write operating over an entire JSON payload.

### 25. What compatibility do you want for existing saved projects, REPL commands, and Python imports? Which of those do you consider commitments today?

**Answer:** This is alpha. Don't worry about compatibility or migration. I'll migrate manually where needed.

## What belongs in this migration?

### 26. What would be a meaningful first milestone you could review and say, “Yes, this is the architecture I meant,” while most of Kayino still runs as it does today?

**Answer:** Start by thinking of this as a refactor. If I have the same functionality but with the new layout, that's success.

### 27. Would you rather review the migration one domain at a time or one shared responsibility at a time? What would make the changes easiest for you to judge?

**Answer:** Start with a skeleton that ONLY has the concepts of Token and Text and a `tokenize|tkz` under `phonology/core.py` that tokenizes an input string or text.

### 28. At what point should TNLP-43 become straightforward, and what work do you expect will still belong to that child issue?

**Answer:** Let's sync on this after the skeleton from 27 is done.

### 29. What is the most likely way this refactor could look tidy in the file tree and still disappoint you in practice?

**Answer:** If I still need to write a ton of bloat and boilerplate in each struct-specific file that seems irrelevant to the gestalt of that struct e.g. if I have to worry about unique ID validation for patterns rather than just worrying about FSA compilation.

### 30. At the final review, what would you want someone to demonstrate before you close TNLP-44?

**Answer:** Being able to add a struct command just by editing that struct-specific file without touching the REPL or struct engine. E.g. the pattern mutation command mentioned before.

## Decisions after review

- **Command dispatch (#16, #22).** The grammar parses input once. The selected handler receives parsed keyword arguments and state.
- **Project state (#7, #20–24).** The REPL and Python API share a domain-neutral project state, saved as one JSON file. Hooks can read across domains. For a struct mutation, the engine commits the change to the targeted struct.
- **Word licensing (#10, #18).** Committing a word reports which patterns license it. A word with zero matches still commits and the status says so. A separate on-demand check reports which stored words are licensed under the current patterns. Both operations should use the same matching function so their answers agree for the same word and patterns.
- **Uniqueness (#16, #29).** At the shared `Symbol` level, bind the reusable uniqueness hook to the `string` field. The hook implements the check across the symbol collection, including tokens and patterns.

### Milestones

1. Demonstrate the Token/Text skeleton by tokenizing a literal string and a stored text. Revisit TNLP-43 after this milestone.
2. Close TNLP-44 when the existing functionality runs under the new layout, a maintainer can expose a struct command by editing its struct-specific file, and the word/FSA workflow works end to end. Demonstrate the latter with a word licensed by multiple patterns and a word licensed by none. Change a pattern and rerun the check on the stored words.
