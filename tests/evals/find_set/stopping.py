"""How the find test set's commands stop, so that nothing they print can hold a private word (v1-e43-t01).

The sentences, titles, links and snippets are the coach's. A command here prints counts, numbers and names of
its own choosing; every way it can fail goes through :func:`run_without_private_words`, which prints a
:class:`Stop`'s own words and, for any other error, its type and the line it came from, never its message:
pydantic, a JSON parser and an HTTP client all quote what they were given.
"""

from __future__ import annotations

import logging
import sys
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Final

__all__ = ["REFUSED", "STOPPED_BY_HAND", "Stop", "run_without_private_words"]

REFUSED: Final = 2
STOPPED_BY_HAND: Final = 130


class Stop(Exception):  # noqa: N818 - what the command says, not a fault of its own
    """The command stops here. Its message is printed as it stands, so it names numbers and never text."""


def run_without_private_words(command: Callable[[], int], *, left_behind: str = "") -> int:
    """`command`'s exit code, with every log and warning off and every error said without its message.

    `left_behind` is what a stop by hand leaves, printed after Ctrl-C.
    """
    before = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return command()
    except Stop as stop:
        print(f"STOP: {stop}", file=sys.stderr)
        return REFUSED
    except KeyboardInterrupt:
        print(f"STOP: stopped by hand. {left_behind}".rstrip(), file=sys.stderr)
        return STOPPED_BY_HAND
    except Exception as error:
        print(f"STOP: {type(error).__name__} at {_where(error)}", file=sys.stderr)
        return REFUSED
    finally:
        logging.disable(before)


def _where(error: BaseException) -> str:
    """The last line of code the error passed through: a file's name and a line number."""
    trace = error.__traceback__
    if trace is None:
        return "an unknown line"
    while trace.tb_next is not None:
        trace = trace.tb_next
    return f"{Path(trace.tb_frame.f_code.co_filename).name}:{trace.tb_lineno}"
