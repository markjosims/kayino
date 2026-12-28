from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from kayino.project import ProjectState

from kayino.models import StructDependencyError
from kayino.structs.query import StructType, get_collection
