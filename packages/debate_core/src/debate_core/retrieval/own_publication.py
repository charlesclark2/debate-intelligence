"""The publication a page names only in its title and in its own header or copyright line (v1-e09-t82).

An encyclopedia's entry may state its author, title and date in its metadata and never name the encyclopedia,
which stands in the `<title>`, in brackets after the entry's own title: "Low Water (Harbor Encyclopedia)".
:func:`read_own_publication` reads it there, for a page whose metadata names no publication:

* **The title's name.** The `<title>` is exactly the title the page states, then one name in brackets. A year,
  a word with no capital, the author, and a kind of article or section ("Opinion", "Guest Essay") are no name.
* **The header.** A header of the page, above the article's title and in no article, menu or list. The name is
  a whole line of it: the link to the site's front page or, in a header with no such link, not even on a
  logo, a line with none that calls itself an encyclopedia. Any other line, or a link to anywhere else, may
  be a section's or another site's.
* **The copyright line.** A line of the page's footer, or one of the page's last lines with none of the
  article's text after it. It says no more before the name than "Copyright © 2026 by the", or it begins with
  the name: "The Harbor Encyclopedia is copyright © 2026". Never one in an article, a list outside the footer,
  a quotation, a caption or a reprint's notice.

**The title's name is verified when the header or the copyright line gives the same one**, a leading "The"
and case aside. Alone it is a guess. So is a name only the header or the copyright line gives, and that one is
read only when it calls itself an encyclopedia: elsewhere such a line says "Home", or names a company.

**Any other site's name** (:func:`read_name_after_the_title`, `v1-e09-t72`) stands last in the `<title>`,
after a bar, a dot or a spaced dash: "Low Water | Harbor News". The same two lines verify it, and alone it is
a guess: on many pages it is the platform's name and not the journal's. Only the last such name counts.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator, Sequence
from dataclasses import dataclass
from typing import Final
from urllib.parse import urljoin, urlsplit

from debate_core.retrieval.own_column import about_others
from debate_core.retrieval.page_title import letters
from debate_core.retrieval.page_tree import BLOCKS, NOT_TEXT, Element

__all__ = ["OwnPublication", "read_name_after_the_title", "read_own_publication"]

_IN_BRACKETS: Final = re.compile(r" \(([^()]+)\)")
_SEPARATOR: Final = re.compile(r"\s*[|·•]\s*|\s+[-–—]\s+")
_NAME_CHARS: Final = 100
_SMALL_WORDS: Final = frozenset(
    ("a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "the", "to", "&")
    + ("de", "del", "der", "des", "di", "du", "et", "la", "le", "und", "y")
)
_KINDS_OF_ARTICLE: Final = frozenset(
    (
        "abstract",
        "analysis",
        "archive",
        "archived",
        "article",
        "articles",
        "audio",
        "blog",
        "book",
        "briefing",
    )
    + ("chapter", "column", "commentary", "culture", "daily", "data", "draft", "editorial", "editorials")
    + ("english", "essay", "essays", "event", "exclusive", "explainer", "fact", "feature", "features", "film")
    + (
        "full",
        "guest",
        "home",
        "html",
        "ideas",
        "interview",
        "interviews",
        "letter",
        "letters",
        "live",
        "long",
    )
    + ("magazine", "movie", "music", "news", "newsletter", "note", "notes", "online", "opinion", "opinions")
    + (
        "paper",
        "part",
        "pdf",
        "photo",
        "photos",
        "podcast",
        "politics",
        "post",
        "preprint",
        "press",
        "preview",
    )
    + ("read", "release", "report", "reports", "research", "review", "reviews", "revised", "science", "sheet")
    + (
        "special",
        "sponsored",
        "story",
        "summary",
        "text",
        "topic",
        "transcript",
        "travel",
        "update",
        "updated",
    )
    + ("version", "video", "videos", "world")
)
"""A name of these words alone is a section or a kind of article, which a site's header may name too."""
_AN_ENCYCLOPEDIA: Final = re.compile(r"p(?:e|ae|æ)dia\b", re.IGNORECASE)
_A_COMPANY: Final = re.compile(
    r"\b(?:company|corp(?:oration)?|foundation|group|inc|limited|llc|ltd|press|publish(?:ers|ing)|society|"
    r"trust)\b",
    re.IGNORECASE,
)

_MENUS: Final = frozenset(
    {"nav", "ul", "ol", "dl", "menu", "select", "form", "button", "article", "main", "aside", "footer"}
)
_MENU_ROLES: Final = frozenset({"navigation", "menu", "menubar", "search", "contentinfo"})
_MENU_TOKENS: Final = re.compile(
    r"(?:^|[-_])(?:nav|navbar|menu|breadcrumbs?|section|category|kicker)(?:$|[-_])"
)
_HEADER_TOKENS: Final = frozenset(
    {"header", "site-header", "masthead", "branding", "site-branding", "site-title", "site-name"}
)
_FRONT_PAGE: Final = re.compile(r"/?(?:(?:index|default|home)\.\w+)?")

_NOT_ITS_OWN: Final = frozenset({"article", "aside", "blockquote", "figure", "head", "main", "nav"})
_LISTED: Final = frozenset({"li", "dd", "dt", "td", "th"})
_FOOTER_TOKENS: Final = frozenset({"footer", "site-footer", "page-footer", "copyright", "colophon"})
_LAST_LINES: Final = 5
_TEXT_CHARS: Final = 150
"""A longer line is the article's text."""
_LINE_CHARS: Final = 400
_MARK: Final = r"(?:copyright|©|\(c\))"
_MARK_THEN_NAME: Final = re.compile(
    rf"(?:^|[.|·•]\s*){_MARK}[\s:]*(?:{_MARK}\s*)?(?:(?:19|20)\d\d(?:\s*[-–—,]\s*(?:(?:19|20)\d\d|present))*[\s,.]*)?"
    r"(?:by\s+)?(?P<name>[^\s.,;|·•()][^.,;|·•()]*)",
    re.IGNORECASE,
)
_NAME_THEN_MARK: Final = re.compile(rf"^(?P<name>[^.,;|·•()]+?),?\s+(?:is\s+)?{_MARK}(?!\w)", re.IGNORECASE)
_A_REPRINT: Final = re.compile(r"\breprint|\bcourtesy of\b|\bused (?:with|by) permission", re.IGNORECASE)
_AFTER_THE_NAME: Final = re.compile(
    r"\s+(?:all rights\b|and (?:its|the) (?:authors|contributors|editors)\b|[-–—]\s).*$", re.IGNORECASE
)


@dataclass(frozen=True, slots=True)
class OwnPublication:
    """The publication a page names, whether two places agree on it, and what they say."""

    name: str
    confirmed: bool
    text: str


def read_own_publication(
    root: Element,
    title_element: str,
    titles: Sequence[str],
    *,
    url: str,
    authors: Collection[str] = (),
) -> OwnPublication | None:
    """The publication the page whose tree is `root` names; None when it names none. `titles` are the titles
    its metadata states, the cite's first; `url` is the page's address; `authors` are nobody's publication."""
    people = {author.casefold() for author in authors}
    shown = [
        (place, name)
        for place, names in (
            ("header", _header_names(root, titles, url)),
            ("copyright line", _copyright_names(root)),
        )
        for name in names
        if _is_a_name(name) and name.casefold() not in people
    ]
    in_title = _named_in_the_title(title_element, titles)
    if in_title is not None and _is_a_name(in_title) and in_title.casefold() not in people:
        said = f"title: {title_element}"
        for place, name in shown:
            if _same(name, in_title):
                return OwnPublication(in_title, True, f"{said}; {place}: {name}")
        a_word = " " not in in_title and _AN_ENCYCLOPEDIA.search(in_title) is None
        if not a_word and title_element not in titles:
            return OwnPublication(in_title, False, said)
    for place, name in shown:
        if _AN_ENCYCLOPEDIA.search(name) is not None and _A_COMPANY.search(name) is None:
            return OwnPublication(_without_the(name), False, f"{place}: {name}")
    return None


def read_name_after_the_title(
    root: Element, title_element: str, titles: Sequence[str], *, url: str, authors: Collection[str] = ()
) -> OwnPublication | None:
    """The site's name at the end of the `<title>`, "Low Water | Harbor News" (`v1-e09-t72`): what follows the
    last bar, dot or spaced dash, when a title the page states elsewhere stands before it. Confirmed when the
    page's header or copyright line gives the same name."""
    *before, last = _SEPARATOR.split(title_element)
    headings = [e.text(spaced_blocks=True) for e in root.iter() if e.tag in ("h1", "h2")]
    stated = {letters(title) for title in (*titles, *headings) if title != title_element} - {""}
    opening = letters(" ".join(before))
    if not before or letters(last) in stated or not any(opening.startswith(title) for title in stated):
        return None
    if not _is_a_name(last) or last.casefold() in {author.casefold() for author in authors}:
        return None
    said = f"title: {title_element}"
    for place, names in (
        ("header", _header_names(root, titles, url)),
        ("copyright line", _copyright_names(root)),
    ):
        for name in names:
            if _same(name, last):
                return OwnPublication(last, True, f"{said}; {place}: {name}")
    return OwnPublication(last, False, said)


def _named_in_the_title(title_element: str, titles: Sequence[str]) -> str | None:
    if not titles or not title_element.startswith(titles[0]):
        return None
    match = _IN_BRACKETS.fullmatch(title_element, len(titles[0]))
    return " ".join(match[1].split()) if match is not None else None


def _is_a_name(text: str) -> bool:
    """Whether `text` is written as a publication's name, and is no kind of article or section."""
    words = text.split()
    if len(text) > _NAME_CHARS or any(character in text for character in "@/:!?"):
        return False
    if any(not any(c.isupper() for c in word) and word not in _SMALL_WORDS for word in words):
        return False
    return any(word.strip(".,'’&-").casefold() not in _KINDS_OF_ARTICLE | _SMALL_WORDS for word in words)


def _without_the(name: str) -> str:
    return re.sub(r"^the\s+", "", name, flags=re.IGNORECASE)


def _same(one: str, other: str) -> bool:
    return _without_the(one).casefold() == _without_the(other).casefold()


# The header -----------------------------------------------------------------------------------------


def _header_names(root: Element, titles: Sequence[str], url: str) -> list[str]:
    """What the page's own header calls the site; see the module docstring."""
    lines: list[tuple[str, Element | None]] = []
    stated = {title.casefold() for title in titles}
    for header in _headers(root, stated):
        lines.extend(_lines_of(header, stated))
    home = [text for text, link in lines if link is not None and _opens_the_front_page(link, url)]
    return home or [
        text for text, link in lines if link is None and _AN_ENCYCLOPEDIA.search(text) is not None
    ]


def _headers(root: Element, titles: Collection[str]) -> Iterator[Element]:
    """The page's own headers above its title, outermost first."""
    waiting = [root]
    while waiting:
        element = waiting.pop()
        if element.tag in NOT_TEXT or element.tag == "head" or _is_a_menu(element):
            continue
        if _is_the_title(element, titles):
            return
        if element.tag == "header" or element.get("role") == "banner" or element.tokens & _HEADER_TOKENS:
            yield element
            continue
        waiting.extend(reversed([child for child in element.children if isinstance(child, Element)]))


def _is_the_title(element: Element, titles: Collection[str]) -> bool:
    return element.tag in ("h1", "h2") and element.text(spaced_blocks=True).casefold() in titles


def _is_a_menu(element: Element) -> bool:
    if element.tag in ("html", "body"):
        return False
    return (
        element.tag in _MENUS
        or element.get("role").lower() in _MENU_ROLES
        or any(_MENU_TOKENS.search(token) for token in element.tokens)
        or bool(about_others(element))
    )


def _lines_of(header: Element, titles: Collection[str]) -> Iterator[tuple[str, Element | None]]:
    """Each line of `header` above the title and outside its menus, with the link it is when it is one; a
    logo's has no text."""
    said: list[str] = []
    waiting: list[Element | str | None] = [None, header]
    while waiting:
        node = waiting.pop()
        if isinstance(node, str):
            said.append(node)
            continue
        if node is not None and _is_the_title(node, titles):
            return
        apart = node is None or node.tag == "a" or node.tag == "br" or node.tag in BLOCKS or _is_a_menu(node)
        if apart:
            if text := " ".join("".join(said).split()):
                yield text, None
            said.clear()
        if node is None or node.tag in NOT_TEXT or _is_a_menu(node):
            continue
        if node.tag == "a":
            yield node.text(spaced_blocks=True), node
            continue
        if apart:
            waiting.append(None)
        waiting.extend(reversed(node.children))


def _opens_the_front_page(link: Element, url: str) -> bool:
    address = link.get("href")
    if not address or address.startswith("#"):
        return False
    page, opened = urlsplit(url), urlsplit(urljoin(url, address))
    return (
        opened.scheme in ("http", "https")
        and opened.netloc.lower().removeprefix("www.") == page.netloc.lower().removeprefix("www.")
        and _FRONT_PAGE.fullmatch(opened.path) is not None
        and not opened.query
    )


# The copyright line ------------------------------------------------------------------------------------


def _copyright_names(root: Element) -> list[str]:
    """Whose the page's own copyright lines say it is; see the module docstring."""
    lines = _lines_with_their_place(root)
    names: list[str] = []
    text_ends = max(
        (n for n, (text, _, inside) in enumerate(lines) if len(text) > _TEXT_CHARS and not inside), default=-1
    )
    last = max(text_ends + 1, len(lines) - _LAST_LINES)
    for index, (text, own, in_footer) in enumerate(lines):
        if not own or not (in_footer or index >= last) or len(text) > _LINE_CHARS or _A_REPRINT.search(text):
            continue
        for pattern in (_NAME_THEN_MARK, _MARK_THEN_NAME):
            if (match := pattern.search(text)) is not None:
                names.append(_without_the(_AFTER_THE_NAME.sub("", match["name"]).strip()))
    return names


def _lines_with_their_place(root: Element) -> list[tuple[str, bool, bool]]:
    """Each line of the page, whether it may be the page's own statement, and whether a footer holds it."""
    lines: list[tuple[str, bool, bool]] = []
    said: list[str] = []
    waiting: list[tuple[Element | str | None, bool, bool]] = [(root, True, False)]
    while waiting:
        node, own, in_footer = waiting.pop()
        if isinstance(node, str):
            said.append(node.replace("\n", " "))
            continue
        if node is None:
            if text := " ".join("".join(said).split()):
                lines.append((text, own, in_footer))
            said.clear()
            continue
        if node.tag in NOT_TEXT:
            continue
        inside = in_footer or node.tag == "footer" or bool(node.tokens & _FOOTER_TOKENS)
        mine = own and node.tag not in _NOT_ITS_OWN and (inside or node.tag not in _LISTED)
        mine = mine and not about_others(node)
        apart = node.tag == "br" or node.tag in BLOCKS
        if apart:
            waiting.append((None, mine, inside))
        waiting.extend((child, mine, inside) for child in reversed(node.children))
        if apart:
            waiting.append((None, own, in_footer))
    if text := " ".join("".join(said).split()):
        lines.append((text, True, False))
    return lines
