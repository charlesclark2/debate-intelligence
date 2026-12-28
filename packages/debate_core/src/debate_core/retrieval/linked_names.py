"""Names under an article's title that link to their writers' own pages (v1-e09-t72).

Some pages name their writers under the title as links to pages about them, with no "By" and no mark that says
"author". :func:`read_linked_names` reads such links as the page's author line. A menu, a topic, a related
story and a person the article is about look much the same, so all of these must hold (the PM's ruling of
2026-12-28), and when one does not the links name nobody:

1. They stand under the title in the page's own column, before the article's text.
2. Their line holds nothing else but "By", "and", commas and titles such as "Dr".
3. Each link's text is a person's full name, and its address is on the same site and ends in the surname.
4. The address has a writers' folder (:data:`_WRITERS`). A folder that may hold anybody (:data:`_ANYBODY`)
   counts
   under a "By" or "Authors" label. With no label it counts only when every name has an office on the next
   line and none of them stands in the article's text outside an author's bio.
5. No name in the list lacks such a link, and the list does not end in "and".
6. No surname is in the title or the first paragraphs, where a person the article is about would be.
7. The line above is no other label ("Photos by", "Topics"), nothing says somebody else wrote the article, and
   the names are no other article's
   (:meth:`~debate_core.retrieval.author_place.AuthorPlaces.opens_anothers_entry`).

What is left is a topic linked in a writers' folder, to somebody the article's opening never names.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final
from urllib.parse import unquote, urljoin, urlsplit

from debate_core.retrieval.author_line import AuthorLine, people_on, says_another_wrote_it
from debate_core.retrieval.author_notes import is_a_bio, on_the_same_site
from debate_core.retrieval.author_place import AuthorPlaces
from debate_core.retrieval.page_title import folded, letters
from debate_core.retrieval.page_tree import Element
from debate_core.retrieval.person_names import (
    TITLES,
    name_words,
    reads_as_a_person,
    same_person,
    states_an_office,
)

__all__ = ["read_linked_names"]

_LINES_READ: Final = 10
_LINE_CHARS: Final = 300
_TEXT_CHARS: Final = 150
"""A longer line is the article's text; one may be a standfirst between the title and the names."""
_OPENING_PARAGRAPHS: Final = 8
_WRITERS: Final = frozenset(
    ("author", "authors", "by", "contributor", "contributors", "writer", "writers", "staff", "columnist")
    + ("columnists", "reporter", "reporters", "bio", "bios", "expert", "experts")
)
_ANYBODY: Final = frozenset(("people", "person", "persons", "profile", "profiles", "team"))
_LABEL: Final = re.compile(r"\W*(?:(?:written\s+)?by|authors?(?:\(s\))?)\b\W*", re.IGNORECASE)
_ANOTHER_LABEL: Final = re.compile(
    r".*\b(?:by|topics?|tags?|people|photos?|photograph\w*|edit\w*|review\w*|interview\w*|translat\w*|with|"
    r"featuring|more from|about|related|read more|see also|in this (?:story|article))\W*",
    re.IGNORECASE,
)
_BESIDE_NAMES: Final = re.compile(r"\b(?:and|&)\b|[\W_]", re.IGNORECASE)
_GOES_ON: Final = re.compile(r"(?:,|\band|&)\W*$", re.IGNORECASE)
_WITH: Final = re.compile(r"^\W*(?:with|and|by)\s+", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class _NameLine:
    index: int
    text: str
    names: tuple[str, ...]
    writers: bool
    """Whether every link's address has a folder for writers alone."""


def read_linked_names(places: AuthorPlaces, url: str) -> AuthorLine | None:
    """The page's linked byline, retrieved from `url`; None when its links under the title are none."""
    title = places.title_line
    if title is None:
        return None
    lines = places.lines
    named: list[_NameLine] = []
    unlinked: list[str] = []
    long_lines = 0
    for index in range(title + 1, min(len(lines), title + 1 + _LINES_READ)):
        line = lines[index]
        long_lines += len(line.text) > _TEXT_CHARS
        if long_lines > 1 or len(line.text) > _LINE_CHARS:
            break
        if (found := _names_on(index, line.text, places.links_on(index), url)) is not None:
            named.append(found)
            continue
        if line.leads_elsewhere:
            break
        if says_another_wrote_it(line.text):
            return None
        unlinked += people_on(_GOES_ON.sub("", _WITH.sub("", line.text)))
    names = tuple(dict.fromkeys(name for line in named for name in line.names))
    if not names or _GOES_ON.search(named[-1].text) is not None:
        return None
    if any(not any(same_person(other, name) for name in names) for other in unlinked):
        return None
    if _is_about(names, places, title):
        return None
    if any(places.opens_anothers_entry(line.index, line.index, names) for line in named):
        return None
    above = lines[named[0].index - 1].text if named[0].index - 1 > title else ""
    labelled = _LABEL.fullmatch(above) is not None or _LABEL.match(named[0].text) is not None
    if not labelled and _ANOTHER_LABEL.fullmatch(above) is not None:
        return None
    if labelled or all(line.writers for line in named):
        return AuthorLine(" / ".join(line.text for line in named), names)
    if not _each_has_an_office(named, places) or _stand_in_the_text(names, places, named[-1].index):
        return None
    return AuthorLine(" / ".join(line.text for line in named), names)


def _names_on(index: int, text: str, links: Sequence[Element], url: str) -> _NameLine | None:
    """The people line `index` links to and names, when it holds nothing else."""
    beside = _LABEL.sub("", text, count=1) if _LABEL.match(text) else text
    names: list[str] = []
    writers = True
    for link in links:
        said = link.text(spaced_blocks=True)
        if not said:
            continue
        name = _without_titles(said)
        folder = _folder_of(link.get("href"), name, url) if reads_as_a_person(name) else None
        if folder is None:
            return None
        names.append(name)
        writers = writers and folder in _WRITERS
        beside = beside.replace(said, " ", 1)
    left = [word for word in beside.split() if word.strip(".,").lower() not in TITLES]
    if not names or _BESIDE_NAMES.sub("", " ".join(left)):
        return None
    return _NameLine(index, text, tuple(names), writers)


def _without_titles(name: str) -> str:
    words = name.split()
    while len(words) > 1 and words[0].strip(".").lower() in TITLES:
        words.pop(0)
    return " ".join(words)


def _folder_of(address: str, name: str, url: str) -> str | None:
    """The folder of writers, else of anybody, that `address` is in, when it is `name`'s page on this site."""
    linked = urljoin(url, address)
    if not address or not on_the_same_site(linked, url):
        return None
    *folders, page = [part for part in unquote(urlsplit(linked).path).split("/") if part] or [""]
    surname = letters(name_words(name)[-1])
    if not letters(re.sub(r"\.\w{2,5}$", "", page)).endswith(surname):
        return None
    kinds = [folder.lower() for folder in folders]
    return next((kind for known in (_WRITERS, _ANYBODY) for kind in kinds if kind in known), None)


def _holds_a_surname(text: str, names: Sequence[str]) -> bool:
    words = set(re.findall(r"[^\W_]+(?:'[^\W_]+)?", folded(text)))
    words |= {word.removesuffix("'s") for word in words}
    return any(folded(name_words(name)[-1]) in words for name in names)


def _is_about(names: Sequence[str], places: AuthorPlaces, title: int) -> bool:
    opening = [line.text for line in places.lines[title + 1 :] if len(line.text) > _TEXT_CHARS]
    said = (places.lines[title].text, *opening[:_OPENING_PARAGRAPHS])
    return any(_holds_a_surname(text, names) for text in said)


def _each_has_an_office(named: Sequence[_NameLine], places: AuthorPlaces) -> bool:
    return all(
        len(line.names) == 1
        and line.index + 1 < len(places.lines)
        and states_an_office(places.lines[line.index + 1].text)
        for line in named
    )


def _stand_in_the_text(names: Sequence[str], places: AuthorPlaces, last: int) -> bool:
    return any(
        _holds_a_surname(line.text, names) and not is_a_bio(line.text) for line in places.lines[last + 1 :]
    )
