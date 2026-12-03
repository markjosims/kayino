## Overview

Mid-migration for struct mutation commands causing cascading errrors in command parsing.

## Evidence

corpus_report_test.py: `oov report` getting parsed as a `MappingNorm` mutation.


## Open questions

1. Why do `add|remove` get parsed correctly with the verb automatically inserted to the command regex, but `map` operations don't get `append|pop` set as the verb automatically?
    - Where are the `add|remove` verbs defined?
        - Answer: the `_STRUCT_VERBS` dict in `grammar.py`: `CommandMeta` keys are read against this
    - What is the branching logic btw a default-verb command like `add|remove` and a particular-verb command like `oov|look|tokenize...`
        - Answer: `_command_pattern()` checks if the supplied `CommandMeta` key is in the `_STRUCT_VERBS` dict
2. Nothing changed to how the `oov` command is parsed. Why is `mappingnorm` given priority over the explicitly recognized verb `oov`?

## Debugging log

