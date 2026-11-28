from functools import partial

from kayino.models import Symbol
from kayino.phonology.structs.token import token_meta
from kayino.structs.add_hooks import unique_by

structs = (token_meta,)
registry_checks = {
    Symbol: (
        partial(
            unique_by,
            registry_name="registry",
            # why is registry_name needed????
            struct_type=Symbol,
            field="string",
        ),
    )
}
