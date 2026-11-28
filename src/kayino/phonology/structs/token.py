"""Token insertion syntax and item-level rules."""

from kayino.models import StructMeta
from kayino.phonology.models import Token
from kayino.repl.argwords import STRING
from kayino.structs.add_hooks import nonempty_string


def success(item: Token) -> str:
    """Format the successful token insertion response."""
    return f"Added token {item.string}"


token_meta = StructMeta(
    model=Token,
    aliases=("token", "tok", "Token"),
    pattern=STRING.format(argname="string"),
    item_checks=(nonempty_string,),
    success=success,
)
