"""Where a page's author name stands, and whether it counts (v1-e09-t71).

A page holds more names than its author's: a menu of essays gives each one's writer, and so does a box of
related articles. Classes and attributes do not tell them apart: a menu's writer is classed "author" too.
The place does. :meth:`AuthorPlaces.of` is the one rule, for an element classed as a byline, a `rel="author"`
link, an `itemprop="author"` element, a byline's date, and the byline excerpts `cite.choose` is shown.

* :attr:`Place.OWN`: with the article's title. Under it, before the text and with no other article's link
  between; or just above it. Also in a sidebar, or elsewhere in the article's column, when each name stands
  alone on a line under the title too. The name counts, and may be verified.
* :attr:`Place.ELSEWHERE`: in the article's own column but away from its title, or in a sidebar that labels it
  ("Author"). The name is kept, never verified. On a page whose title is not found, no place is better.
* :attr:`Place.OTHERS`: in a menu, a footer, comments, a box about other articles, a link that says more than
  the name, or another article's entry. The name is nobody's here: no author, no candidate, no excerpt.

:meth:`AuthorPlaces.opens_anothers_entry` asks the same of a line that names an author with no mark at all,
"By Mara Quell" or a link to her own page, for :mod:`~debate_core.retrieval.author_line` and
:mod:`~debate_core.retrieval.linked_names` (`v1-e09-t72`).

**Another article's entry** is a list item, a table row, a box or one line that also links to another
article: a linked heading, or a link of four words or more. Menus with shorter titles are known by their
repetition: entries side by side, each with a link and then a different name.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Final

from debate_core.retrieval.author_names import is_link_text
from debate_core.retrieval.own_column import (
    A_TITLES_WORDS,
    BESIDE_THE_ARTICLE,
    OwnColumn,
    PageLine,
    about_others,
    may_open_an_article,
    read_own_column,
)
from debate_core.retrieval.page_tree import HEADINGS, Element
from debate_core.retrieval.person_names import names_a_body, states_an_office

__all__ = ["AuthorPlaces", "NamedElement", "Place"]

_LINES_READ: Final = 20
"""How far from the title a byline may stand: share buttons put one right byline on the sixteenth line."""
_TEXT_CHARS: Final = 150
"""A longer line is the article's text; one may be a standfirst between the title and the byline."""
_MENU_ROLES: Final = frozenset({"navigation", "menu", "contentinfo"})
_ENTRIES: Final = frozenset({"li", "article", "dd", "tr"})
_WHOLE_PAGE: Final = frozenset({"#document", "html", "body", "main"})
_ENTRY_CHARS: Final = 600
_BOX_CHARS: Final = 300
"""How much text an entry, or a box beyond the name itself, holds before it is the article's own column."""
_LABEL: Final = re.compile(r"\W*(?:(?:authors?|written by|by|contributors?)\b|\w+ by\b)", re.IGNORECASE)
_LABEL_CHARS: Final = 400
_AND_THE_STAFF: Final = re.compile(r"(?:,|\band\b|&)(?:\s+[\w.'’-]+){0,4}\s+staff\s*$", re.IGNORECASE)
_LABEL_DEPTH: Final = 5
_ABOUT_A_NAME: Final = re.compile(r"\b(?:by|and|written|words|dr|prof|professor|author)\b", re.IGNORECASE)
_WORDS_BESIDE_A_NAME: Final = 2
_SET_OFF_BEFORE: Final = re.compile(r"\W*(?:(?:written )?by|and|&)\b\W*", re.IGNORECASE)
_SET_OFF_AFTER: Final = re.compile(r"[\s,;&]+(?:and)?\W*$", re.IGNORECASE)
_BEFORE_AN_OUTLET: Final = re.compile(r"\s*[,|·•/]\s*|\s+[-–—]\s+")
_BRACKETED: Final = re.compile(r"\[[^\]]*\]")


class Place(Enum):
    """Whose a name is, by where it stands; see the module docstring."""

    OWN = "with the article's title"
    ELSEWHERE = "away from the title"
    OTHERS = "another article's, or the site's"


@dataclass(frozen=True, slots=True)
class NamedElement:
    """An element that may name the page's author, and the names read from it."""

    element: Element
    names: tuple[str, ...]


class AuthorPlaces:
    """The places of one page's names. `titles` are the titles the page states of itself; `named` is every
    element of it that may name an author, by which a menu's repeated entries are known. `column` is its own
    column, when that was read before."""

    def __init__(
        self,
        root: Element,
        titles: Sequence[str],
        named: Sequence[NamedElement],
        column: OwnColumn | None = None,
    ) -> None:
        self._column = read_own_column(root) if column is None else column
        self._title = self._column.title_line(titles)
        self._parents = {
            id(child): element
            for element in root.iter()
            for child in element.children
            if isinstance(child, Element)
        }
        self._names: dict[int, tuple[str, ...]] = {}
        for one in named:
            self._names.setdefault(id(one.element), one.names)
        self._everyone = {name for one in named for name in one.names}
        self._everyone |= {one.element.text(spaced_blocks=True) for one in named if one.element.tag == "a"}
        self._order = {id(element): index for index, element in enumerate(root.iter())}
        self._links: dict[int, list[Element]] = {}
        for element in root.iter():
            if element.tag == "a" and id(element) in self._column.opens_on:
                self._links.setdefault(self._column.opens_on[id(element)], []).append(element)

    @property
    def lines(self) -> tuple[PageLine, ...]:
        """The lines of the article's own column."""
        return self._column.lines

    @property
    def title_line(self) -> int | None:
        """Which of the :attr:`lines` is the article's title."""
        return self._title

    @property
    def title_found(self) -> bool:
        return self._title is not None

    def of(self, element: Element, names: tuple[str, ...]) -> Place:
        """Where `element`, which names `names`, stands."""
        labelled_box = False
        link: Element | None = None
        for holder in self._holders(element):
            if _is_a_menu(holder):
                return Place.OTHERS
            others = about_others(holder)
            if any(word != "sidebar" for word in others):
                return Place.OTHERS
            labelled_box = labelled_box or holder.tag == "aside" or bool(others)
            if link is None and holder.tag == "a":
                link = holder
        if link is not None and link is not element and not _is_only(self._up_to_known_words(link), names):
            return Place.OTHERS
        if labelled_box:
            if not self._is_labelled(element):
                return Place.OTHERS
        else:
            line = self._column.opens_on.get(id(element))
            if line is None or self._is_anothers_entry(element, names):
                return Place.OTHERS
            if self._shares_its_line(line, element, names):
                return Place.OTHERS
            under = self._title is not None and line >= self._title
            if not under and self._shares_a_box(element, names):
                return Place.OTHERS
            if self._stands_with_the_title(line, names):
                return Place.OWN
            if under and self._shares_a_box(element, names):
                return Place.OTHERS
        return Place.OWN if self._stand_under_the_title(names) else Place.ELSEWHERE

    def _up_to_known_words(self, link: Element) -> str:
        """What `link` says, without the known words after the names it begins with: "Mara Quell Published May
        3, 2026" (:mod:`~debate_core.retrieval.joined_by`), "Mara Quell, The Boston Globe"."""
        said = link.text(spaced_blocks=True)
        said = _AND_THE_STAFF.sub("", self._column.joined_by.names_alone(said) or said)
        *names, last = _BEFORE_AN_OUTLET.split(said)
        return " ".join(names) if len(last.split()) <= A_TITLES_WORDS and names_a_body(last) else said

    def is_in_the_article(self, element: Element) -> bool:
        """Whether `element` stands in the article's own column, and in no menu that stands there too."""
        return id(element) in self._column.opens_on and not self.is_in_a_menu(element)

    def is_in_a_menu(self, element: Element) -> bool:
        """Whether `element` stands in the page's head, a menu or a footer."""
        return any(map(_is_a_menu, self._holders(element)))

    def line_of(self, element: Element) -> int | None:
        """The line of the column that `element` opens on; None for one outside the column."""
        return self._column.opens_on.get(id(element))

    def links_on(self, line: int) -> tuple[Element, ...]:
        """The links that open on line `line` of the column, in page order."""
        return tuple(self._links.get(line, ()))

    def names_marked_on(self, line: int) -> tuple[tuple[str, ...], ...]:
        """The names of each element marked as an author's that opens on line `line` of the column."""
        return tuple(
            names for one, names in self._names.items() if names and self._column.opens_on.get(one) == line
        )

    def opens_anothers_entry(self, first: int, last: int, names: tuple[str, ...]) -> bool:
        """Whether the author line on lines `first` to `last`, which names `names`, is another article's: the
        next line is that article's title, or the line shares a box with a link to it (`v1-e09-t72`)."""
        follows = last + 1
        if follows not in (self._title, len(self.lines)) and self._opens_an_article(follows, names):
            return True
        said = self.lines[first].as_printed
        holder = self._smallest_around(first, said)
        return holder is not None and self._shares_a_box(holder, names, said)

    def _smallest_around(self, line: int, said: str) -> Element | None:
        """The smallest element that holds what line `line` says."""
        found: Element | None = None
        waiting: Element | None = self._column.root
        while waiting is not None:
            holding = (
                child
                for child in reversed(waiting.children)
                if isinstance(child, Element)
                and self._column.opens_on.get(id(child), line + 1) <= line
                and said in child.text(spaced_blocks=True)
            )
            waiting = next(holding, None)
            found = waiting or found
        return found

    def _holders(self, element: Element) -> Iterator[Element]:
        """`element` and every element around it, from the inside out."""
        holder: Element | None = element
        while holder is not None:
            yield holder
            holder = self._parents.get(id(holder))

    def _holds_the_title(self, element: Element) -> bool:
        return self._title is not None and any(
            inner.tag in ("h1", "h2") and self._column.opens_on.get(id(inner)) == self._title
            for inner in element.iter()
        )

    def _is_labelled(self, element: Element) -> bool:
        """Whether a sidebar says whose name this is: "Author", "By", "News by"."""
        for depth, holder in enumerate(self._holders(element)):
            text = holder.text(spaced_blocks=True)
            if depth == _LABEL_DEPTH or len(text) > _LABEL_CHARS:
                return False
            if _LABEL.match(text):
                return True
        return False

    def _stands_with_the_title(self, line: int, names: tuple[str, ...]) -> bool:
        if self._title is None:
            return False
        below = line >= self._title
        between = range(self._title + 1, line) if below else range(line + 1, self._title)
        long_lines = sum(len(self._column.lines[index].text) > _TEXT_CHARS for index in between)
        return (
            len(between) <= _LINES_READ
            and long_lines <= below
            and not any(self._opens_an_article(index, names) for index in between)
        )

    def _shares_its_line(self, line: int, element: Element, names: tuple[str, ...]) -> bool:
        """Whether the name's own line links to another article too: "Why a River Changes Course, Dana Pike".
        After a name, a link that states an office is where its person works, and no article."""
        return line != self._title and any(
            self._is_an_articles_title(link, names)
            and not (
                self._order[id(link)] > self._order[id(element)]
                and states_an_office(link.text(spaced_blocks=True))
            )
            for link in self._links.get(line, ())
        )

    def _opens_an_article(self, index: int, names: tuple[str, ...]) -> bool:
        """Whether line `index` is another article's title, and not an author's name or a share button."""
        line = self._column.lines[index]
        stated = _BRACKETED.sub("", line.text).strip()
        a_name = stated in self._everyone or any(
            name in line.text or name.startswith(stated) for name in names
        )
        if a_name or not line.leads_elsewhere:
            return False
        return any(may_open_an_article(link) for link in self._links.get(index, ()))

    def _stand_under_the_title(self, names: tuple[str, ...]) -> bool:
        """Whether each name also stands alone on a line between the title and the text, and before any other
        article's title."""
        if self._title is None or not names:
            return False
        stated: set[str] = set()
        long_lines = 0
        first = self._title + 1
        for index, line in enumerate(self._column.lines[first : first + _LINES_READ], first):
            long_lines += len(line.text) > _TEXT_CHARS
            if long_lines > 1 or self._opens_an_article(index, names):
                break
            stated.add(_SET_OFF_AFTER.sub("", _SET_OFF_BEFORE.sub("", line.text, count=1)).strip())
        return stated.issuperset(names)

    # Another article's entry ----------------------------------------------------------------------

    def _is_anothers_entry(self, element: Element, names: tuple[str, ...]) -> bool:
        """Whether the list item or row it stands in is another article's, or one of a row of such entries."""
        for holder in self._holders(element):
            if holder.tag in _WHOLE_PAGE or self._holds_the_title(holder):
                return False
            text = holder.text(spaced_blocks=True)
            if len(text) > _ENTRY_CHARS:
                return False
            if holder.tag in _ENTRIES and self._links_to_an_article(holder, names):
                return True
            if self._is_one_of_a_row(holder, names):
                return True
        return False

    def _is_one_of_a_row(self, entry: Element, names: tuple[str, ...]) -> bool:
        """Whether `entry` gives a title and then a name, and an entry beside it another title and name."""
        parent = self._parents.get(id(entry))
        if parent is None or not self._titles_a_name(entry, names, names):
            return False
        return any(
            isinstance(other, Element)
            and other is not entry
            and other.tag == entry.tag
            and any(
                theirs and theirs != names and self._titles_a_name(other, theirs, names)
                for inner in other.iter()
                if (theirs := self._names.get(id(inner))) is not None
            )
            for other in parent.children
        )

    def _titles_a_name(self, entry: Element, names: tuple[str, ...], besides: tuple[str, ...]) -> bool:
        """Whether `entry` holds a link to a page, no author's, and after it an element naming `names`."""
        linked = [
            self._order[id(inner)]
            for inner in entry.iter()
            if inner.tag == "a"
            and may_open_an_article(inner)
            and not is_link_text(text := inner.text(spaced_blocks=True))
            and not _is_only(text, (*names, *besides), spare=0)
        ]
        return bool(linked) and any(
            self._names.get(id(inner)) == names and self._order[id(inner)] > linked[0]
            for inner in entry.iter()
        )

    def _shares_a_box(self, element: Element, names: tuple[str, ...], said: str | None = None) -> bool:
        """Whether the smallest box with more in it than the name links to another article. `said` is what the
        element says of the author, when it may hold more."""
        mine = element.text(spaced_blocks=True) if said is None else said
        for holder in self._holders(element):
            text = holder.text(spaced_blocks=True)
            too_much = len(text) > len(mine) + _BOX_CHARS
            if holder.tag in _WHOLE_PAGE or too_much or self._holds_the_title(holder):
                return False
            if text != mine and self._links_to_an_article(holder, names):
                return True
        return False

    def _links_to_an_article(self, box: Element, names: tuple[str, ...]) -> bool:
        return any(inner.tag == "a" and self._is_an_articles_title(inner, names) for inner in box.iter())

    def _is_an_articles_title(self, link: Element, names: tuple[str, ...]) -> bool:
        """Whether `link` is another article's title, by its length or as a heading, and not a name's."""
        text = link.text(spaced_blocks=True)
        words = len(text.split())
        return (
            may_open_an_article(link)
            and not is_link_text(text)
            and words >= 2
            and text not in self._everyone
            and not (any(name in text for name in names) and _is_only(self._up_to_known_words(link), names))
            and (words >= A_TITLES_WORDS or self._is_a_heading(link))
        )

    def _is_a_heading(self, link: Element) -> bool:
        return any(inner.tag in HEADINGS for inner in link.iter()) or any(
            holder.tag in HEADINGS for holder in self._holders(link)
        )


def _is_a_menu(element: Element) -> bool:
    """Whether `element` is the page's head, a menu or a footer, by its tag or by its role."""
    return element.tag in BESIDE_THE_ARTICLE - {"aside"} or element.get("role").lower() in _MENU_ROLES


def _is_only(text: str, names: tuple[str, ...], *, spare: int = _WORDS_BESIDE_A_NAME) -> bool:
    """Whether `text` holds the `names` and no more than `spare` words besides."""
    for name in names:
        text = text.replace(name, " ")
    return len(re.findall(r"\w+", _ABOUT_A_NAME.sub(" ", text))) <= spare
