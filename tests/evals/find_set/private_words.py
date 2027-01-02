"""Looks for the test set's private words in a branch: its files, its commits and its commit messages
(v1-e43-t01, condition C).

The repository is public and a pull request's commits outlive the merge, so this runs on the operator's Mac,
where the private files are, before a push. It looks for every title of four words or more, every link, and
any six words in a row of a sentence or a snippet, and prints how many it found and in which commit or
changed file, never what.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Final

from tests.evals.find_set.saved_search import SavedSearch
from tests.evals.find_set.stopping import Stop

__all__ = ["PrivateWords", "branch_texts"]

RUN_OF_WORDS: Final = 6
SHORTEST_TITLE: Final = 4
_WORD: Final = re.compile(r"[a-z0-9]+")


def _words(text: str) -> list[str]:
    return _WORD.findall(text.casefold())


class PrivateWords:
    """What must not be found, held as tuples of words and as links without their scheme."""

    def __init__(self, sentences: Iterable[str], searches: Iterable[SavedSearch]) -> None:
        self._runs: set[tuple[str, ...]] = set()
        self._links: set[str] = set()
        for sentence in sentences:
            self._add(sentence, whole_from=1)
        for saved in searches:
            for query in saved.reading.queries:
                self._add(query, whole_from=SHORTEST_TITLE)
            responses = [
                status.response
                for status in (*saved.statuses, *(again.status for again in saved.asked_again))
                if status.response is not None
            ]
            for result in (one for response in responses for one in response.results):
                self._add(result.title, whole_from=SHORTEST_TITLE)
                self._add(result.snippet or "", whole_from=RUN_OF_WORDS)
                for link in (result.url, result.canonical_url, result.open_access_url):
                    place = (link or "").partition("://")[2].rstrip("/").casefold()
                    if "/" in place:
                        self._links.add(place)
        self._lengths = sorted({len(run) for run in self._runs})

    def _add(self, text: str, *, whole_from: int) -> None:
        words = _words(text)
        if whole_from <= len(words) < RUN_OF_WORDS:
            self._runs.add(tuple(words))
        for start in range(len(words) - RUN_OF_WORDS + 1):
            self._runs.add(tuple(words[start : start + RUN_OF_WORDS]))

    def __len__(self) -> int:
        return len(self._runs) + len(self._links)

    def found_in(self, text: str) -> int:
        """How many private runs of words and links `text` holds."""
        words = _words(text)
        found = {
            run
            for length in self._lengths
            for start in range(len(words) - length + 1)
            if (run := tuple(words[start : start + length])) in self._runs
        }
        plain = text.casefold()
        return len(found) + sum(link in plain for link in self._links)


def _git(repository: Path, *arguments: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repository), *arguments], capture_output=True, check=False, encoding="utf-8",
        errors="replace",
    )  # fmt: skip
    if done.returncode != 0:
        raise Stop(f"git {arguments[0]} failed, so the branch was not checked")
    return done.stdout


def branch_texts(repository: Path, base: str) -> Sequence[tuple[str, str]]:
    """Each commit since `base` with its message and changes, then every file changed or not yet committed."""
    texts: list[tuple[str, str]] = []
    for commit in _git(repository, "rev-list", f"{base}..HEAD").split():
        shown = _git(repository, "show", "--cc", "--format=%an%n%B", "--unified=0", commit)
        texts.append((f"commit {commit[:12]}", re.sub(r"(?m)^[+-]", " ", shown)))
    changed = _git(repository, "diff", "--name-only", "-z", f"{base}...HEAD").split("\0")
    waiting = _git(repository, "diff", "--name-only", "-z", "HEAD").split("\0")
    new = _git(repository, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    for name in sorted({name for name in (*changed, *waiting, *new) if name}):
        path = repository / name
        if path.is_file():
            texts.append((f"file {name}", path.read_text(encoding="utf-8", errors="replace")))
    return texts
