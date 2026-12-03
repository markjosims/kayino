import os
import sys

from loguru import logger

LOGLEVEL = os.environ.get("KAYINO_LOGLEVEL", "warning").upper()

logger.add(sys.stderr, level=LOGLEVEL)


def main() -> None:
    from kayino.repl.app import repl

    repl()
