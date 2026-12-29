"""The find test set's private folder: written for the coach's account alone, and never inside a git folder
(v1-e43-t01; the PM's ruling 10 of 2026-12-29).

Every file is written whole beside its place and then moved there, so a stop never leaves half a file.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from fcntl import LOCK_EX, LOCK_NB, flock
from pathlib import Path
from typing import Any, Final

from tests.evals.find_set.stopping import Stop

__all__ = ["SECOND_COPY", "SET_FOLDER", "TRY_OUT_FOLDER", "PrivateFolder"]

SET_FOLDER: Final = Path("~/.debate-intelligence/find-test-set")
TRY_OUT_FOLDER: Final = Path("~/.debate-intelligence/find-test-set-try-out")
"""The made-up page the coach tries first, beside the private folder."""
SECOND_COPY: Final = Path("~/Documents/debate/find-test-set/copy")

_LOCK: Final = ".lock"


class PrivateFolder:
    """A folder only the coach's account can read. Making one refuses a place inside a git folder."""

    def __init__(self, path: Path) -> None:
        self.path = path.expanduser().resolve()
        for folder in (self.path, *self.path.parents):
            if (folder / ".git").exists():
                raise Stop("the folder given is inside a git folder; nothing was written")
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path.chmod(0o700)

    def write_bytes(self, name: str, content: bytes) -> Path:
        target = self.path / name
        for folder in reversed([parent for parent in target.parents if parent.is_relative_to(self.path)]):
            folder.mkdir(mode=0o700, exist_ok=True)
        descriptor, waiting = tempfile.mkstemp(dir=target.parent, prefix=".writing-")  # made 0600
        try:
            with os.fdopen(descriptor, "wb") as file:
                file.write(content)
                file.flush()
                os.fsync(file.fileno())
            os.replace(waiting, target)
        except BaseException:
            Path(waiting).unlink(missing_ok=True)
            raise
        return target

    def write_json(self, name: str, document: Any) -> Path:
        text = json.dumps(document, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
        return self.write_bytes(name, text.encode("utf-8"))

    def read_bytes(self, name: str) -> bytes | None:
        """The file's bytes, or None when there is none."""
        try:
            return (self.path / name).read_bytes()
        except FileNotFoundError:
            return None

    def read_json(self, name: str) -> Any:
        """The file's document, or None when there is no file."""
        content = self.read_bytes(name)
        if content is None:
            return None
        try:
            return json.loads(content)
        except ValueError:
            raise Stop(f"{name} in the private folder is not readable JSON") from None

    def names(self, pattern: str) -> list[str]:
        return sorted(str(path.relative_to(self.path)) for path in self.path.glob(pattern) if path.is_file())

    def copy_to(self, other: PrivateFolder) -> int:
        """Copy every file to `other` and check each copy; how many there are. Nothing there is deleted."""
        if other.path == self.path or other.path.is_relative_to(self.path):
            raise Stop("the second copy must be outside the private folder")
        names = [name for name in self.names("**/*") if not Path(name).name.startswith(".")]
        for name in names:
            content = (self.path / name).read_bytes()
            other.write_bytes(name, content)
            if (other.path / name).read_bytes() != content:
                raise Stop("the second copy does not match the private folder")
        return len(names)

    @contextmanager
    def only_one_command(self) -> Iterator[None]:
        """Hold the folder for one command, so a second paste can't run beside the first."""
        descriptor = os.open(self.path / _LOCK, os.O_WRONLY | os.O_CREAT, 0o600)
        try:
            try:
                flock(descriptor, LOCK_EX | LOCK_NB)
            except BlockingIOError:
                raise Stop("another command is using the private folder; wait for it to end") from None
            yield
        finally:
            os.close(descriptor)
