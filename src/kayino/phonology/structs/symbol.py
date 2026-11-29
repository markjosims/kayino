"""Meta for Symbols (Tokens and Patterns)"""

from kayino.models import StructMeta
from kayino.phonology.models import Symbol
from kayino.repl.argwords import STRING
from kayino.structs.add_hooks import nonempty_string



token_meta = StructMeta(
    model=Token,
    aliases=("token", "tok", "Token"),
    pattern=STRING.format(argname="string"),
    item_checks=(nonempty_string,),
    success=success,
)
    partial(
            unique_by,
            struct_type=Symbol,
            field="string",
        )
