"""The article's own column: a page's lines outside its menus, footers, sidebars and boxes about others
(v1-e09-t59; its own module since v1-e09-t71).

:func:`read_own_column` walks the page once and keeps, for each line, whether it leads to another article,
and for each element, the line it opens on. :mod:`~debate_core.retrieval.author_line` reads the lines, and
:mod:`~debate_core.retrieval.author_place` reads both.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Final

from debate_core.retrieval.joined_by import JoinedBy
from debate_core.retrieval.page_title import is_the_title, letters, title_forms
from debate_core.retrieval.page_tree import BLOCKS, HEADINGS, NOT_TEXT, Element

__all__ = [
    "A_TITLES_WORDS",
    "BESIDE_THE_ARTICLE",
    "OwnColumn",
    "PageLine",
    "about_others",
    "may_open_an_article",
    "read_own_column",
]

BESIDE_THE_ARTICLE: Final = frozenset({"head", "aside", "nav", "footer"})
_ELSEWHERE: Final = re.compile(
    r"(?:^|[-_])(?:related|sidebar|recommended|recommendations|recirc|recirculation|promo|trending|popular|"
    r"newsletter|teasers?|comments?|(?:read|up)-next|more-(?:from|stories|on|in))(?=$|[-_])"
)
"""A class or id that says an element is about other articles."""
_A_SITES_NAME: Final = frozenset({"og:site_name", "application-name"})
A_TITLES_WORDS: Final = 4
_AN_ISSUE: Final = re.compile(r"\b(?:vol(?:ume)?|issue|no|number)\b\.?\s*\d", re.IGNORECASE)
"""A journal links the issue an article is in, beside its title: "March 2026, Volume 9, Issue 3"."""
_SHARING: Final = re.compile(
    r"\W*(?:share|tweet|follow|print|e-?mail|save|download|(?:also\s+)?available\s+in)\b", re.IGNORECASE
)
"""How the text of a link begins that shares the article, or opens it as a file or in another language."""
_SHARED_TO: Final = re.compile(
    r"facebook|twitter|//(?:www\.)?x\.com/|linkedin|reddit|whatsapp|bsky|threads\.|/share|"
    r"google\.\w+/preferences|\bzoom\.us/",
    re.IGNORECASE,
)
"""Sites a page's buttons lead to, which hold no articles: to share it, to prefer its site in a search, to
join its webinar."""
_NO_PAGE: Final = ("#", "mailto:", "javascript:")
"""How a link that opens no other page begins."""
_SHORTEST_TITLE_CUT: Final = 12
_SHORTEST_TITLE_HELD: Final = 20
"""How many letters a heading needs to be the title cut short, and a title to be found within a heading."""
_LONGER_THAN_THE_TITLE: Final = 80


@dataclass(frozen=True, slots=True)
class PageLine:
    """One line or paragraph of the page's own column (`v1-e09-t59`)."""

    text: str
    """What it says, with the space that a page left out after "By", and a bar between a byline's names and
    what follows them: "By Mara Quell | Staff Writer" (:mod:`~debate_core.retrieval.joined_by`)."""
    leads_elsewhere: bool = False
    """Whether it is another article's title: a link that is a heading, or of four words or more, and that
    names no journal's issue."""
    joined: str | None = None
    """The line exactly as the page has it, when such a space or bar was put in (`v1-e09-t87`)."""
    may_say: tuple[str, ...] = ()
    """What the line may say as well, when nothing shows which it says: "BY MARA QUELL" for "BYMARA QUELL",
    or "By Mara Quell | Harbor" for "By Mara QuellHarbor" (`v1-e09-t91`). The shortest names come first."""
    runs_on: bool = False
    """Whether that is because two of its words may have run together, so that it may hide a label too."""

    @property
    def as_printed(self) -> str:
        return self.joined or self.text

    @property
    def quoted(self) -> str:
        """The line as a cite quotes it: as the page prints it, unless :attr:`text` only adds a space."""
        only_spaced = "".join(self.text.split()) == "".join(self.as_printed.split())
        return self.text if only_spaced else self.as_printed


@dataclass(frozen=True, slots=True)
class OwnColumn:
    """The lines of a page's own column, and where its elements stand among them."""

    lines: tuple[PageLine, ...]
    opens_on: dict[int, int] = field(repr=False)
    """The line each element of the column opens on, by the element's `id()`."""
    root: Element = field(repr=False)
    joined_by: JoinedBy = field(repr=False)

    def title_line(self, titles: Sequence[str]) -> int | None:
        """The line of the article's own title, one of the `titles` the page states: its first heading that
        reads as the title, an `h1` before an `h2`, else the first line that does. None when none does."""
        forms = {letters(form): None for title in titles for form in title_forms(title)}
        wanted = [form for form in forms if form]

        def reads_as_it(text: str) -> bool:
            said = letters(text)
            return bool(said) and (
                is_the_title(said, wanted)
                or (len(said) >= _SHORTEST_TITLE_CUT and any(form.startswith(said) for form in wanted))
                or any(len(form) >= _SHORTEST_TITLE_HELD and form in said for form in wanted)
            )

        elements = [element for element in self.root.iter() if id(element) in self.opens_on]
        for tag in ("h1", "h2"):
            for element in elements:
                if element.tag == tag and reads_as_it(element.text(spaced_blocks=True)):
                    return self.opens_on[id(element)]
        longest = max(map(len, titles), default=0) + _LONGER_THAN_THE_TITLE
        return next(
            (
                index
                for index, line in enumerate(self.lines)
                if len(line.text) <= longest and reads_as_it(line.text)
            ),
            None,
        )


def read_own_column(root: Element) -> OwnColumn:
    """The own column of the page whose tree is `root`."""
    lines: list[PageLine] = []
    opens_on: dict[int, int] = {}
    said: list[tuple[str, bool]] = []

    def end_the_line() -> None:
        text = " ".join("".join(piece for piece, _ in said).split())
        linked = all(in_a_link or not piece.strip() for piece, in_a_link in said)
        a_title = heading > 0 or len(text.split()) >= A_TITLES_WORDS
        if text:
            lines.append(PageLine(text, linked and a_title and _AN_ISSUE.search(text) is None))
        said.clear()

    heading = 0
    waiting: list[tuple[Element | str | None, bool, bool]] = [(root, False, False)]
    while waiting:
        node, in_a_link, closes_a_heading = waiting.pop()
        if isinstance(node, str):
            said.append((node.replace("\n", " "), in_a_link))
            continue
        if node is None:
            end_the_line()
            heading -= closes_a_heading
            continue
        if node.tag in NOT_TEXT or node.tag in BESIDE_THE_ARTICLE or about_others(node):
            continue
        in_a_link = in_a_link or node.tag == "a"
        if node.tag == "br" or node.tag in BLOCKS:
            end_the_line()
            heading += node.tag in HEADINGS
            waiting.append((None, in_a_link, node.tag in HEADINGS))
        opens_on[id(node)] = len(lines)
        waiting.extend((child, in_a_link, False) for child in reversed(node.children))
    end_the_line()
    joined_by = JoinedBy([line.text for line in lines], _site_names(root))
    apart = tuple(
        _with_words_apart(line, joined_by, goes_on)
        for line, goes_on in zip(lines, joined_by.go_on(), strict=True)
    )
    return OwnColumn(apart, opens_on, root, joined_by)


def _with_words_apart(line: PageLine, joined_by: JoinedBy, goes_on: bool) -> PageLine:
    spaced = joined_by.spaced(line.text, a_byline=goes_on)
    may_say = joined_by.other_readings(line.text, a_byline=goes_on)
    if spaced == line.text and not may_say:
        return line
    runs_on = bool(may_say) and joined_by.runs_on(line.text, a_byline=goes_on)
    return replace(line, text=spaced, joined=line.text, may_say=may_say, runs_on=runs_on)


def _site_names(root: Element) -> list[str]:
    return [
        element.get("content")
        for element in root.iter()
        if element.tag == "meta"
        and _A_SITES_NAME & {element.get("name").lower(), element.get("property").lower()}
    ]


def about_others(element: Element) -> tuple[str, ...]:
    """The words of the element's own class or id that set it beside the article; none when nothing does. One
    that holds the page's `h1` is the article's own column, whatever its class says ("has-sidebar")."""
    if element.tag in ("html", "body", "main", "article"):
        return ()
    words = tuple(match[0].strip("-_") for token in element.tokens for match in _ELSEWHERE.finditer(token))
    return () if words and any(inner.tag == "h1" for inner in element.iter()) else words


def may_open_an_article(link: Element) -> bool:
    """Whether `link` opens a page, and neither shares this one nor names a journal's issue."""
    address, text = link.get("href"), link.text(spaced_blocks=True)
    if not address or address.startswith(_NO_PAGE) or _SHARED_TO.search(address):
        return False
    return bool(text) and not ("://" in text or _SHARING.match(text) or _AN_ISSUE.search(text))
