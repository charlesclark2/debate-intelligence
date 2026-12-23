"""One `affected_tests.py --run` at a time on a machine, whichever worktree starts it (v1-e41-t39).

Several sessions work on one Mac, each in its own worktree, and two affected sets at once each take
more than twice as long. So a run takes a lock first, and a second run waits, saying which worktree
holds the lock and since when.

The lock is `flock` on a file in the repository's common git directory, which all its worktrees
share. The operating system drops it when the process that took it ends, however it ends, so a killed
run never leaves it held; the words in the file only say who holds it. The processes a run starts do
not inherit it.

A session runs the script under `scripts/hard_stop.py`'s 600 seconds, and the wait must not use them
up. hard_stop.py names a file in the environment variable `hard_stop.CLOCK`; a run that has to wait
writes `waiting` there, which stops the clock, and `running` when its turn comes, which starts it again
from zero. The variable is dropped before anything else is started, so that a test that runs either
script cannot reach the clock of the run it is part of.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import hard_stop

LOCK_NAME = "affected-tests-run.lock"
POLL_SECONDS = 0.5


def lock_path(root: Path) -> Path:
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return Path(common.stdout.strip()) / LOCK_NAME


def _say(message: str) -> None:
    print(f"affected_tests: {message}", file=sys.stderr, flush=True)


@contextlib.contextmanager
def held(root: Path) -> Iterator[None]:
    """Hold the lock, once every run before this one has ended."""
    clock = os.environ.pop(hard_stop.CLOCK, None)
    with lock_path(root).open("a+", encoding="utf-8") as lock:
        if not _taken(lock.fileno()):
            _wait(lock.fileno(), Path(lock.name), clock)
        lock.truncate(0)
        lock.write(f"{root} (process {os.getpid()}), since {time.strftime('%Y-%m-%d %H:%M:%S')}")
        lock.flush()
        try:
            yield
        finally:
            lock.truncate(0)


def _taken(descriptor: int) -> bool:
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def _wait(descriptor: int, path: Path, clock: str | None) -> None:
    started = time.monotonic()
    _tell(clock, hard_stop.WAITING)
    named = None
    while not _taken(descriptor):
        holder = path.read_text(encoding="utf-8")
        if holder and holder != named:  # empty for the moment between taking the lock and signing it
            _say(f"waiting for the run in {holder}. The wait does not count toward the time limit.")
            named = holder
        time.sleep(POLL_SECONDS)
    _tell(clock, hard_stop.RUNNING)
    _say(f"waited {time.monotonic() - started:.0f} s; this run starts now.")


def _tell(clock: str | None, state: str) -> None:
    if clock is not None:
        with contextlib.suppress(OSError), open(clock, "a", encoding="utf-8") as file:
            file.write(f"{state}\n")
