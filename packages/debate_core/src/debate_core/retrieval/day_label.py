"""Whether the line before a printed day is a label, and of what (v1-e09-t87; the PM's ruling of 2026-12-28).

"Comments due", "Deadline" and "Effective date" stand right before a day as "Published" does, and no list
holds every such label. So the rule asks the other way around: **a short line right before the day is a
label, and holds the day back, unless something shows that it is none.** :meth:`LinesBeforeADay.hold_back`
says which it is. It is no label when it is one of these:

* A known label of publication ("Published", "Date"), or a picture's credit, a reading time or a button.
* The page's title, or its description.
* Its author: a name the page states as an author, a byline, or the author's role under either. A name that
  the page states nowhere counts when it reads as a person's and holds no ordinary word, which is one of
  :data:`_A_LABELS_WORD` or one the page also writes in small letters.
* **A section's name, when the page itself shows that it is one.** A label and a section's name look alike,
  so the words do not decide it. The page types or tags its article with the section, names its site so,
  links to it in a menu, or has it as a folder of its own address or of the line's own link. A few names
  that nearly every site uses (:data:`_SECTIONS`) need no such sign. One of :data:`_A_LABELS_WORD` makes the
  line a label all the same: a menu may link to "Deadlines".

A day whose own line says that it was published, or gives its author before it, needs no line before it.
Only a line that says "reprinted" holds back even that one: the day is the first print's.

**Its limits.** A section that nothing on the page shows as one holds the day back, and the cite shows it
marked. A label of two capitalized words that no list holds, and that the page writes nowhere else, reads as
a name.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final
from urllib.parse import unquote, urlsplit

from debate_core.retrieval.author_line import people_on
from debate_core.retrieval.author_place import AuthorPlaces
from debate_core.retrieval.page_title import letters
from debate_core.retrieval.person_names import names_nobody, same_person, states_an_office
from debate_core.retrieval.stated_dates import WHOLE_DAY

__all__ = ["LinesBeforeADay", "PageNames"]

_PARTICLE_CHARS: Final = 3
_DAY_ONCE_MORE: Final = re.compile(rf"\W*{WHOLE_DAY}", re.IGNORECASE)
_WORDS: Final = 12
"""A longer line is a standfirst or the text, unless it ends as a label does."""
_A_LABELS_WORD: Final = re.compile(
    r"\b(?:dates?|days?|due|deadlines?|effective|expir\w+|until|till|valid|void|opens?|opening|clos(?:es?|ed|ing)|"
    r"starts?|starting|begins?|beginning|ends?|ending|doors|when|where|what|before|after|appl(?:y|ications?)|"
    r"regist(?:er|ration)|rsvp|meetings?|conference|webinar|comments?|submi\w+|nominations?|enters?|entry|"
    r"force|adopted|enacted|signed|filed|issued|decided|argued|approved|received|accepted|scheduled|retrieved|"
    r"archived|reprint\w*|republished|originally|sessions?|sale|sold|delivery|ships?|available|next|last|"
    r"born|died|founded|joined|upcoming|reviewed|checked|current|copyright)\b",
    re.IGNORECASE,
)
"""Words of labels. They only take away what else would show a line to be a name's or a section's; a label
with none of them holds the day back as well."""
_REPRINTED: Final = re.compile(
    r"\b(?:reprint\w*|republished|originally|first\s+(?:published|appeared)|appeared\s+in)\b", re.IGNORECASE
)
_OF_PUBLICATION: Final = re.compile(
    r"\W*(?:(?:first\s+)?(?:published|posted|released)(?:\s+(?:online|on))*|(?:publication|release|posting)\s+date|"
    r"date(?:\s+(?:published|posted|of\s+publication))?)\W*",
    re.IGNORECASE,
)
_SAYS_IT_WAS_PUBLISHED: Final = re.compile(r"\b(?:published|posted|publication)\b", re.IGNORECASE)
_READING_TIME: Final = re.compile(
    r"\W*(?:reading\s+time\W*)?\d+[\s-]*min(?:ute)?s?\b(?:\s+(?:read|listen))?\W*", re.IGNORECASE
)
_A_PICTURES: Final = re.compile(
    r"\W*(?:(?:image|photo(?:graph)?|picture|cover|illustration)s?\s*(?:credits?\b|by\b|courtesy\b|source\b|:)|"
    r"credits?\s*(?::|$))",
    re.IGNORECASE,
)
_A_BUTTON: Final = re.compile(
    r"\W*(?:(?:main\s+)?menu|search|share(?:\s+this(?:\s+\w+)?)?|print|save|listen|subscribe|home|sign\s+in|"
    r"log\s+in|skip\s+to(?:\s+\w+){1,3})\W*",
    re.IGNORECASE,
)
_SECTIONS: Final = frozenset(
    ("news", "opinion", "analysis", "commentary", "politics", "policy", "business", "world", "science")
    + (
        "technology",
        "health",
        "research",
        "economy",
        "education",
        "environment",
        "culture",
        "essay",
        "essays",
    )
    + ("blog", "article", "articles", "report", "reports", "press release", "press releases", "editorial")
    + ("feature", "features", "national security", "foreign policy", "defense", "energy", "climate", "law")
)
_BETWEEN_SECTIONS: Final = re.compile(r"\s*[/>›»|·•—,]\s*|\s+[-–]\s+")
_AN_ISSUE: Final = re.compile(r"\W*(?:vol(?:ume)?|issue|no|number)\b\.?\s*\d+\W*", re.IGNORECASE)
_AN_OUTLET: Final = re.compile(r"\s*[,(|].*")
"""What follows a writer's name on its line: "Mara Quell, Harbor News"."""
_BY: Final = re.compile(r"\W*(?P<what>(?:[^\W\d_][\w'’-]*\s+){0,3})by\b[\s:]*(?P<whom>.+)", re.IGNORECASE)
_DONE_BY_A_WRITER: Final = frozenset({"written", "posted", "published", "reported", "authored"})


@dataclass(frozen=True, slots=True)
class PageNames:
    """What a page states of itself that may also stand before its day."""

    authors: tuple[str, ...] = ()
    sites: tuple[str, ...] = ()
    sections: tuple[str, ...] = ()
    """Those its article is typed or tagged with, and what its menus link to."""
    descriptions: tuple[str, ...] = ()
    address: str = ""


class LinesBeforeADay:
    """The lines of one page's column, asked what stands right before a day."""

    def __init__(self, places: AuthorPlaces, names: PageNames) -> None:
        self._places = places
        self._lines = [line.text for line in places.lines]
        self._names = names
        self._sites = _spelled(names.sites)
        self._sections = (
            _SECTIONS_SPELLED | self._sites | _spelled((*names.sections, *_folders(names.address)))
        )
        title = places.title_line
        shown = () if title is None else (self._lines[title],)
        self._sentences = _spelled((*shown, *names.descriptions))

    def hold_back(self, index: int, before_the_day: str) -> bool:
        """Whether the day on line `index` stands under a label that is none of its publication.
        `before_the_day` is what its own line says before it."""
        first = next((one for one in range(index - 1, -1, -1) if letters(self._lines[one])), None)
        if first is None or first == self._places.title_line:
            return False
        line = self._lines[first]
        if _OF_PUBLICATION.fullmatch(line) is not None:
            return False
        if _REPRINTED.search(line) is not None and not self._is_a_sentence(line):
            return True
        if _SAYS_IT_WAS_PUBLISHED.search(before_the_day) or self._is_a_byline(before_the_day):
            return False
        return self._is_a_label(first)

    def _is_a_label(self, index: int) -> bool:
        line = self._lines[index]
        if any(form.fullmatch(line) for form in (_READING_TIME, _A_BUTTON)):
            return False
        if self._is_a_sentence(line) or _A_PICTURES.match(line) or self._names_the_author(index):
            return False
        if len(line.split()) > _WORDS:
            return line.rstrip().endswith(":")
        return not self._is_a_section(index)

    def _is_a_sentence(self, line: str) -> bool:
        """Whether it is the page's title once more, or its description."""
        return letters(line) in self._sentences

    def _names_the_author(self, index: int) -> bool:
        line = self._lines[index]
        if self._is_a_name(line) or self._is_a_byline(line):
            return True
        above = self._lines[index - 1] if index > 0 else ""
        a_role = states_an_office(line) and _A_LABELS_WORD.search(line) is None
        return a_role and (self._is_a_name(above) or self._is_a_byline(above))

    def _is_a_name(self, line: str) -> bool:
        if _BY.fullmatch(line) is not None:
            return False
        people = people_on(line)
        alone = _AN_OUTLET.sub("", line)
        if any(names and all(map(self._is_an_author, names)) for names in (people, people_on(alone))):
            return _A_LABELS_WORD.search(line[len(alone) :]) is None
        return bool(people) and _A_LABELS_WORD.search(line) is None and not self._writes_small(line)

    def _is_an_author(self, name: str) -> bool:
        return any(same_person(name, author) for author in self._names.authors)

    def _is_a_byline(self, line: str) -> bool:
        """Whether it is "By Mara Quell", "Essay by Mara Quell" or "By Harbor News Staff"."""
        if (match := _BY.fullmatch(line.strip())) is None:
            return False
        what, whom = match["what"].lower().split(), match["whom"].strip()
        people = people_on(whom) or people_on(_AN_OUTLET.sub("", whom))
        if any(word.endswith("ed") and word not in _DONE_BY_A_WRITER for word in what):
            return False
        if people:
            return not set(what) - _DONE_BY_A_WRITER or all(map(self._is_an_author, people))
        stated = letters(whom) in self._sites | _spelled(self._names.authors)
        return stated or (names_nobody(whom) and _A_LABELS_WORD.search(whom) is None)

    def _writes_small(self, line: str) -> bool:
        """Whether the page also writes a word of `line` in small letters, as it writes no name."""
        words = {word.strip(".,'’()").lower() for word in line.split()}
        return any(
            re.search(rf"(?<![\w'’-]){re.escape(word)}(?![\w'’-])", other)
            for word in words
            if len(word) > _PARTICLE_CHARS
            for other in self._lines
        )

    def _is_a_section(self, index: int) -> bool:
        line = self._lines[index]
        if _A_LABELS_WORD.search(line) is not None or line.rstrip().endswith(":"):
            return letters(line) in self._sites
        linked = {
            letters(link.text(spaced_blocks=True))
            for link in self._places.links_on(index)
            if letters(link.text(spaced_blocks=True)) in _spelled(_folders(link.get("href"), whole=True))
        }
        line = _DAY_ONCE_MORE.sub(" ", line)
        if not letters(line):
            return False
        parts = [letters(part) for part in _BETWEEN_SECTIONS.split(line) if _AN_ISSUE.fullmatch(part) is None]
        shown = self._sections | linked
        return letters(line) in shown or all(part in shown for part in parts if part)


def _spelled(names: Iterable[str]) -> frozenset[str]:
    return frozenset(letters(name) for name in names) - {""}


_SECTIONS_SPELLED: Final = _spelled(_SECTIONS)


def _folders(address: str, *, whole: bool = False) -> Sequence[str]:
    """The folders of `address`, and its last part too when it is a link's `whole` one."""
    parts = [unquote(part) for part in urlsplit(address).path.split("/") if part]
    return parts if whole else parts[:-1]
