"""Searching within a saved search: narrowing a `search --save` file's results locally (v1-e08-t27).

v1-e08-t15's proposal, section 3, ruled a follow-up by the PM on 2026-11-12. A student who saved a
broad search narrows what it already found with words of their own: `debate-research search --within
<saved file> 'words'`. Nothing is asked of any provider: the file holds every result, its title, and
the subjects the providers gave it.

**The rule.** A saved result is kept when its title holds every word typed, or when one of its
subjects holds every word typed. A text *holds* a word when the word is one of its words, compared as
v1-e08-t15 compares a subject with a query (:func:`~debate_core.application.search_narrowing.words`):

* words are runs of letters and digits, so a hyphen, an apostrophe (straight `'` or curly `’`) or any
  other mark splits one: `mammoth's` is `mammoth` and `s`, and `made-up` is `made` and `up`;
* case is ignored (`casefold`);
* a word matches a whole word, never part of one: `extinct` is not in `extinction`;
* every word must be in the same text: the title, or one subject. A title holding one word and a
  subject the other does not keep the result.

Kept results keep their saved rank, and come in the order of that rank. No abstract is read: a saved
file has none, and only the title and the subjects' names are matched.

**A file saved before this version** has no per-result `subjects` (t15's `--save` wrote only the
page's `narrowing`). Its words match titles alone, and :attr:`WithinMatch.by_subjects` says so, so the
CLI can say so. A file whose results carry no subjects at all reads the same way, since `subjects` is
left out of a result that has none: either way, only titles could be matched.

**What is a saved search.** The JSON object `search --save` writes, read for what this module needs:
a `search_id`, a `query`, and a `results` list whose every item has a whole-number `rank` of 1 or more,
a string `title` and, when present, `subjects` as a list of objects each with a string `name`.
Anything else refuses with :class:`NotASavedSearch`, whose message says why. Other keys are left as
they were saved, untouched.

Which subjects a result carries when it is saved is
:func:`~debate_core.application.search_narrowing.result_subjects`'s, re-exported here: every record's
subjects, a name once ignoring case, as v1-e08-t15's narrowing counts them.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from debate_core.application.search_narrowing import result_subjects, words

__all__ = [
    "NoWordsToMatch",
    "NotASavedSearch",
    "SavedResult",
    "SavedSearch",
    "WithinMatch",
    "read_saved_search",
    "result_subjects",
    "within",
]


class NotASavedSearch(ValueError):
    """The document is not what `search --save` writes. The message says why, after "it" or "its"."""


class NoWordsToMatch(ValueError):
    """The words typed hold no letter or digit, so there is nothing to match."""


@dataclass(frozen=True, slots=True)
class SavedResult:
    """One saved result: what matching reads, and the result as it was saved."""

    rank: int
    title: str
    subjects: tuple[str, ...]
    """The names of its subjects, in their saved order; empty when it was saved with none."""
    saved: Mapping[str, Any]
    """The result exactly as the file holds it."""


@dataclass(frozen=True, slots=True)
class SavedSearch:
    """A saved search's query and results, and the document they were read from."""

    query: str
    results: tuple[SavedResult, ...]
    document: Mapping[str, Any]

    @property
    def keeps_subjects(self) -> bool:
        """Whether any result carries subjects; a file saved before v1-e08-t27 has none."""
        return any(result.subjects for result in self.results)


@dataclass(frozen=True, slots=True)
class WithinMatch:
    """What :func:`within` kept, out of how many."""

    words: frozenset[str]
    kept: tuple[SavedResult, ...]
    """In saved rank."""
    of: int
    """How many results the file holds."""
    by_subjects: bool
    """Whether subjects could be matched; False when no result carries any (titles only)."""


def read_saved_search(document: object) -> SavedSearch:
    """The saved search `document` holds, or :class:`NotASavedSearch` saying why it is not one."""
    if not isinstance(document, dict):
        raise NotASavedSearch(f"it holds a JSON {_json_kind(document)}, not a search object")
    saved: dict[str, Any] = document  # pyright: ignore[reportUnknownVariableType]
    if not isinstance(saved.get("search_id"), str):
        raise NotASavedSearch("it has no search_id")
    query = saved.get("query")
    if not isinstance(query, str):
        raise NotASavedSearch("it has no query")
    results = saved.get("results")
    if not isinstance(results, list):
        raise NotASavedSearch("it has no results list")
    items: list[object] = results  # pyright: ignore[reportUnknownVariableType]
    return SavedSearch(
        query=query,
        results=tuple(_saved_result(position, item) for position, item in enumerate(items, start=1)),
        document=saved,
    )


def _saved_result(position: int, item: object) -> SavedResult:
    if not isinstance(item, dict):
        raise NotASavedSearch(f"its result {position} is not an object")
    result: dict[str, Any] = item  # pyright: ignore[reportUnknownVariableType]
    rank = result.get("rank")
    if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
        raise NotASavedSearch(f"its result {position} has no rank")
    title = result.get("title")
    if not isinstance(title, str):
        raise NotASavedSearch(f"its result {position} has no title")
    return SavedResult(rank=rank, title=title, subjects=_subject_names(position, result), saved=result)


def _subject_names(position: int, result: Mapping[str, Any]) -> tuple[str, ...]:
    if "subjects" not in result:
        return ()
    subjects = result["subjects"]
    refused = NotASavedSearch(f"its result {position}'s subjects are not a list of named subjects")
    if not isinstance(subjects, list):
        raise refused
    entries: list[object] = subjects  # pyright: ignore[reportUnknownVariableType]
    names: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise refused
        named: dict[str, Any] = entry  # pyright: ignore[reportUnknownVariableType]
        name = named.get("name")
        if not isinstance(name, str):
            raise refused
        names.append(name)
    return tuple(names)


def _json_kind(value: object) -> str:
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string"
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    return "number"


def within(search: SavedSearch, typed: str) -> WithinMatch:
    """The saved results that hold every word of `typed`, in saved rank (see the module docstring).

    Raises :class:`NoWordsToMatch` when `typed` holds no word.
    """
    wanted = words(typed)
    if not wanted:
        raise NoWordsToMatch(typed)
    kept = tuple(
        result
        for result in sorted(search.results, key=lambda result: result.rank)
        if wanted <= words(result.title) or any(wanted <= words(name) for name in result.subjects)
    )
    return WithinMatch(words=wanted, kept=kept, of=len(search.results), by_subjects=search.keeps_subjects)
