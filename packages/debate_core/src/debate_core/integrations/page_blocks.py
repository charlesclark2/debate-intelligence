"""A stored page's own text, in order, against the text an extractor kept of it (v1-e09-t44).

Two uses, one reading:

* :func:`put_back` gives the extractor the article's text its library dropped, in its place;
* :class:`PageTextPassageCheck` says what a card's passage goes past that its snapshot still lacks.

The check trusts nothing the extractor decided. It reads the page's bytes, lines them up with the
snapshot as stored, and looks at what was not matched, whatever put the snapshot together.

## Reading a page

A page is a list of *runs*: the text between two block boundaries, whitespace collapsed as a browser
collapses it. A row of a data table is one run. Hidden text is skipped, except a hidden element holding
most of the article, which is a page its own script unhides. So neither use sees a paragraph a page hides
until its reader clicks, nor words in a picture or a frame. A formula's words are in its run's text
and are not compared, because the extractor writes a formula its own way.

## Judging a run nothing matched

Its *box* is the largest element around it that holds nothing the extractor kept, so a name on a wrapper
around the whole article says nothing about it. The coach's answers of 2026-12-25 then give one of three:

* `ARTICLE`: boxed stories, sidebars, epigraphs, pull quotes that say something new, tables, headings,
  posts, lists and paragraphs. The extractor puts these back, and the check names them.
* `NOT_ARTICLE`: advertisements, sign-up forms, related links, navigation, bylines, tags, captions,
  footnotes, and a quote that repeats the article. Neither puts them in nor names them.
* `UNCLEAR`: prose in a box named like furniture, or furniture that reads like prose. It is never put
  in, and the check always names it: a person decides.
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final, cast

from debate_core.integrations.page_markup import HtmlElement, decode_page, parse_page
from debate_core.retrieval.extraction import (
    DocumentKind,
    ExtractionError,
    UnsupportedContentType,
    document_kind_of,
)
from debate_core.retrieval.passage_check import (
    MissingText,
    PassageCheck,
    TextKind,
    Uncheckable,
    align_words,
    words_of,
)

__all__ = ["Judgement", "PageTextPassageCheck", "PageReading", "Run", "Standing", "put_back", "read_page"]

_SKIPPED: Final = frozenset(
    {
        "script", "style", "noscript", "template", "head", "annotation", "annotation-xml", "select", "option",
        "button", "input", "textarea", "title", "desc", "metadata", "audio", "video", "object", "canvas",
        "iframe", "label",
    }
)  # fmt: skip
_INLINE: Final = frozenset(
    {
        "a", "abbr", "acronym", "b", "bdi", "bdo", "big", "br", "cite", "code", "data", "del", "dfn", "em",
        "font", "i", "img", "ins", "kbd", "mark", "math", "nobr", "picture", "q", "rb", "rt", "ruby", "s",
        "samp", "small", "span", "strike", "strong", "sub", "sup", "time", "tspan", "tt", "u", "var", "wbr",
    }
)  # fmt: skip
_SPAN_PARAGRAPHS: Final = frozenset({"ltx_p", "ltx_para"})
"""LaTeXML (ar5iv and arXiv's own HTML) writes the paragraphs of a text box as spans."""
_DIVISIONS: Final = frozenset({"section", "ul", "ol", "dl", "li", "dd", "blockquote", "p", "span"})
"""What an article is divided into, and a strip of links to other articles is not."""
_HEADINGS: Final = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})

_SENTENCE_WORDS: Final = 12
_REPEAT_WORDS: Final = 6
_MOSTLY_REPEATED: Final = 0.8
"""A set-off quote with this share of its threes of words in the article repeats it."""
_PARTLY_REPEATED: Final = 0.5
"""One with this share may say something new or may not: a person decides."""
_LEAST_LINED_UP: Final = 0.9
"""The share of a passage's words its page must show, in order, before their comparison means anything."""
_LONGEST_OPENING: Final = 60
_FURTHEST_TEXT: Final = 12
"""How many captions and advertisements may stand between a heading and the text under it."""
_LONGEST_CELL: Final = 600
_LONGEST_NOTE_NUMBER: Final = 20
_LEAST_HIDDEN_ARTICLE: Final = 1500


def _names(*words: str) -> re.Pattern[str]:
    return re.compile(rf"(?:^|[\s_-])(?:{'|'.join(words)})(?:$|[\s_-])", re.IGNORECASE)


_FURNITURE_NAME: Final = _names(
    r"ads?", r"ad-\w+", r"advert\w*", r"sponsor\w*", r"newsletter\w*", r"subscri\w+", "signup", "sign-up",
    "share", "sharing", "social", "nav", "navbar", "navigation", "menu", r"breadcrumbs?", "byline",
    r"authors?", r"tags?", r"comments?", r"cookie\w*", "paywall", "toc", "screen-reader-text",
    "visually-hidden", "sr-only", r"code-block-\d+",
)  # fmt: skip
"""Names a page gives only to what is not its article, whatever is written in it."""
_MAYBE_FURNITURE_NAME: Final = _names(
    "related", r"recommend\w*", "more-on", "taxonomy", "topics", r"promo\w*", "popup", r"member\w*",
    r"donat\w*", r"download\w*", "button", "btn", "bookmark", r"kg-bookmark\w*", "irpp_button",
    "internallink", "publish-date", "timestamp", "meta", "metatable", "metadata", "latest", "citation",
    "cta", "ctabutton", "toolbar", "tools", "follow", "print", r"enlarge\w*", "teaser", r"explore\w*",
    r"language\w*", "licen[sc]e", "copyright", "supplementary", "extra-services", r"csl-\w+",
)  # fmt: skip
"""Names a page gives to furniture and, now and then, to a box its writer wants read."""
_CAPTION_NAME: Final = _names(r"wp-caption\w*", r"\w*caption\w*", r"credits?", r"\w*figure-description")
_FOOTNOTE_NAME: Final = _names(
    r"foot-?notes?", r"end-?notes?", "ltx_note", r"fn\d*", "references?", "reflist", "ref-list",
    "bibliography", "ltx_bibliography",
)  # fmt: skip
_KEYWORDS_NAME: Final = _names(r"\w*keywords?")
_POST_NAME: Final = _names(
    "twitter-tweet", "instagram-media", "bluesky-embed", "mastodon-embed", "tiktok-embed"
)
_QUOTE_NAME: Final = _names(r"pull-?quotes?", "blockquote", "epigraph")

_LABEL: Final = re.compile(
    r"\W*(?:advertisement|sponsored|sponsor message|share( this)?( article| story)?|subscribe|related|"
    r"read more|see more|story continues.*|copy link|print|email|facebook|twitter|x|linkedin|download.*|"
    r"back to top|listen.*|follow.*|\d+ ?min(ute)? read|loading.*|image|photo|link copied.*|skip .*|"
    r"toggle.*|expand.*|close|full size image|show (more|less))?\W*",
    re.IGNORECASE,
)
_AD_LABEL: Final = re.compile(
    r"\W*(?:advertisement|advertising|sponsored( content)?|sponsor message|paid (post|content))\W*",
    re.IGNORECASE,
)
_POINTER: Final = re.compile(
    r"\W*(?:(?:read|watch|listen|see also|related|more|also read|read (?:more|also|next)|recommended|"
    r"keywords?|tags?|topics?|filed under)\s*[:|\u2014]|sign up|subscribe|this article is part of|"
    r"(?:recommended|related|popular) (?:stories|articles|reading|posts|content|research)|more (?:on|from)\b|"
    r"about the authors?\b|further reading|most (?:popular|read)|how to cite|cite (?:as|this)\b|"
    r"(?:received|accepted|published|updated|revised|last updated|first published)\b[^.]{0,40}\d{4}\W*$|"
    r"you need (?:to enable )?javascript|(?:apa|mla|bluebook|chicago|harvard|bibtex)\W*$)",
    re.IGNORECASE,
)
_CAPTION_START: Final = re.compile(
    r"\W*(?:sources?|photo|image|credit|figure|fig\.?|chart|table|notes?)\s*(?:\d+[a-z]?)?\s*[:.|]",
    re.IGNORECASE,
)
_BIOGRAPHY: Final = re.compile(
    r"\b(?:is|was) (?:an?|the) (?:[\w\u2019'-]+ ){0,8}(?:fellow|professor|reporter|writer|editor|director|"
    r"correspondent|columnist|author|journalist|analyst|researcher|economist|lecturer)\b",
    re.IGNORECASE,
)
_OFFER: Final = re.compile(
    r"\b(?:members?-only|newsletters?|free trial|free for \d+ days|email address|your inbox|unsubscribe|"
    r"sign up (?:for|to|now|today))\b",
    re.IGNORECASE,
)
_HAS_A_WORD: Final = re.compile(r"[^\W\d_]{2}")
_NOTE_NUMBER: Final = re.compile(r"\W*\d{1,3}\W*")
_SENTENCE_END: Final = re.compile(r"[.!?:;\u2026][\"'\u201d\u2019)\]]*(?:\s*\[?\d*\]?)$")


class Standing(Enum):
    """Whether an unmatched run is the article's, by the coach's answers."""

    ARTICLE = auto()
    UNCLEAR = auto()
    NOT_ARTICLE = auto()


@dataclass(slots=True, eq=False)
class Run:
    """The text between two block boundaries of a page."""

    text: str
    words: list[str]
    element: HtmlElement
    row: HtmlElement | None = None
    linked_away: int = 0
    """How many of its characters are links that leave the page."""
    linked_within: int = 0
    first_word: int = 0


@dataclass(frozen=True, slots=True)
class Judgement:
    standing: Standing
    kind: TextKind
    boxed: bool = True
    """False for words set straight into an element the kept text partly holds."""


@dataclass(frozen=True, slots=True)
class PageReading:
    """A page's runs, which of their words the kept text holds, and a judgement of each run it lacks."""

    runs: list[Run]
    words: list[str]
    matched: dict[int, int]
    kept: frozenset[int]
    """The runs the kept text holds, by position in `runs`."""
    judged: dict[int, Judgement]
    holds_kept: frozenset[HtmlElement]
    """Every element with a kept run inside it."""


# --------------------------------------------------------------------------------------------
# The page's runs
# --------------------------------------------------------------------------------------------


def _tag(element: HtmlElement) -> str | None:
    tag = cast(object, element.tag)  # a comment's tag is a function; the stubs say str
    return tag.rpartition("}")[2].lower() if isinstance(tag, str) else None


def _class_and_id(element: HtmlElement) -> str:
    return f"{element.get('class') or ''} {element.get('id') or ''}"


def _is_hidden(element: HtmlElement) -> bool:
    style = (element.get("style") or "").replace(" ", "").lower()
    return (
        element.get("hidden") is not None
        or "display:none" in style
        or "visibility:hidden" in style
        or (element.get("aria-hidden") == "true" and _tag(element) != "math")
    )


def _text_length(element: HtmlElement) -> int:
    return sum(len(str(piece)) for piece in element.itertext())


def _is_a_note_inside_a_sentence(element: HtmlElement) -> bool:
    """A footnote's whole text set where its number stands, which a page hides or floats; not the number."""
    names = _class_and_id(element)
    return _text_length(element) > _LONGEST_NOTE_NUMBER and _FOOTNOTE_NAME.search(names) is not None


def _is_block(element: HtmlElement, tag: str) -> bool:
    if tag == "span" and _SPAN_PARAGRAPHS.intersection((element.get("class") or "").split()):
        return True
    return tag not in _INLINE


def _is_data_table(table: HtmlElement) -> bool:
    """A table that holds data, not one a page is laid out with: several cells a row, none an essay."""
    if table.find(".//table") is not None or table.get("role") == "presentation":
        return False
    rows = list(table.iter("tr"))
    cells = [[cell for cell in row if _tag(cell) in {"td", "th"}] for row in rows]
    return (
        len(rows) >= 2
        and sum(len(row) >= 2 for row in cells) * 2 >= len(rows)
        and all(_text_length(cell) <= _LONGEST_CELL for row in cells for cell in row)
    )


class _Reader:
    """Walks a page once and collects its runs."""

    def __init__(self, article_length: int) -> None:
        self._shell = max(_LEAST_HIDDEN_ARTICLE, article_length // 2)
        self.runs: list[Run] = []
        self._data_tables: dict[HtmlElement, bool] = {}
        self._start()

    def _start(self, owner: HtmlElement | None = None) -> None:
        self._pieces: list[str] = []
        self._compared: list[str] = []
        self._owner = owner
        self._away = self._within = 0

    def _flush(self, row: HtmlElement | None = None) -> None:
        text = " ".join("".join(self._pieces).split())
        if text and self._owner is not None:
            self.runs.append(
                Run(
                    text=text,
                    words=words_of("".join(self._compared)),
                    element=self._owner,
                    row=row,
                    linked_away=self._away,
                    linked_within=self._within,
                )
            )
        self._start()

    def _add(self, text: str | None, owner: HtmlElement, link: str | None, formula: bool) -> None:
        if not text:
            return
        if text.strip() and self._owner is None:
            self._owner = owner
        self._pieces.append(text)
        self._compared.append(" " if formula else text)
        if link is not None:
            length = len(" ".join(text.split()))
            if link.startswith("#") or not link:
                self._within += length
            else:
                self._away += length

    def walk(
        self,
        element: HtmlElement,
        *,
        link: str | None = None,
        row: HtmlElement | None = None,
        formula: bool = False,
    ) -> None:
        tag = _tag(element)
        if tag is None or tag in _SKIPPED:
            return
        if _is_hidden(element) and _text_length(element) < self._shell:
            return
        if tag == "a":
            link = (element.get("href") or "").strip()
        formula = formula or tag == "math"
        if tag in _INLINE and _is_a_note_inside_a_sentence(element):
            return
        block = _is_block(element, tag)
        if tag == "br" or (block and row is not None):
            self._pieces.append(" ")
            self._compared.append(" ")
        elif block:
            self._flush()
        starts_row = tag == "tr" and row is None and self._in_data_table(element)
        inner = element if starts_row else row
        self._add(element.text, element, link, formula)
        for child in element:
            self.walk(child, link=link, row=inner, formula=formula)
            self._add(child.tail, element, link, formula)
        if starts_row:
            self._flush(row=element)
        elif block and row is not None:
            self._pieces.append(" ")
            self._compared.append(" ")
        elif block:
            self._flush()

    def _in_data_table(self, row: HtmlElement) -> bool:
        table = next((above for above in row.iterancestors() if _tag(above) == "table"), None)
        if table is None:
            return False
        if table not in self._data_tables:
            self._data_tables[table] = _is_data_table(table)
        return self._data_tables[table]


def _runs_of(tree: HtmlElement, article_length: int) -> list[Run]:
    body = tree.find("body")
    reader = _Reader(article_length)
    reader.walk(body if body is not None else tree)
    position = 0
    for run in reader.runs:
        run.first_word = position
        position += len(run.words)
    return reader.runs


# --------------------------------------------------------------------------------------------
# Judging what the kept text lacks
# --------------------------------------------------------------------------------------------


def read_page(tree: HtmlElement, kept_text: str) -> PageReading:
    """`tree`'s runs lined up with `kept_text`, and a judgement of every run it does not hold."""
    runs = _runs_of(tree, len(kept_text))
    words = [word for run in runs for word in run.words]
    kept_words = words_of(kept_text)
    matched = align_words(words, kept_words)
    kept = frozenset(
        index
        for index, run in enumerate(runs)
        if run.words and 2 * sum(at in matched for at in _positions(run)) >= len(run.words)
    )
    _settle_strays(runs, kept, words, matched)
    judge = _Judge(runs, kept, kept_words)
    # Last first: a heading is judged by what comes after it.
    judged = {index: judge.judge(index) for index in reversed(range(len(runs))) if index not in kept}
    return PageReading(
        runs=runs, words=words, matched=matched, kept=kept, judged=judged, holds_kept=judge.holds_kept
    )


def _settle_strays(
    runs: Sequence[Run], kept: frozenset[int], words: Sequence[str], matched: dict[int, int]
) -> None:
    """Give a stray match inside a run that is not kept to the kept run beside it, or to nothing.

    A paragraph that opens with "The", after a box that opens with "The", lines up either way. The word
    is the paragraph's: the box is not in the text.
    """
    page_of = {at_kept: at for at, at_kept in matched.items()}
    strays = [
        at for index, run in enumerate(runs) if index not in kept for at in _positions(run) if at in matched
    ]
    for order, step in ((strays[::-1], -1), (strays, 1)):
        for at in order:
            beside = page_of.get(matched[at] - step) if at in matched else None
            if beside is not None and beside + step not in matched and words[beside + step] == words[at]:
                page_of[matched[at]] = beside + step
                matched[beside + step] = matched.pop(at)
    for at in strays:
        matched.pop(at, None)


def _positions(run: Run) -> range:
    return range(run.first_word, run.first_word + len(run.words))


def _once(answer: Callable[[HtmlElement], bool]) -> Callable[[HtmlElement], bool]:
    answers: dict[HtmlElement, bool] = {}

    def ask(element: HtmlElement) -> bool:
        if element not in answers:
            answers[element] = answer(element)
        return answers[element]

    return ask


def _threes(words: Sequence[str]) -> list[tuple[str, ...]]:
    return [tuple(words[at : at + 3]) for at in range(len(words) - 2)]


def _reads_as_prose(run: Run) -> bool:
    return (
        len(run.words) >= _SENTENCE_WORDS
        and _SENTENCE_END.search(run.text) is not None
        and 2 * run.linked_away <= len(run.text)
    )


class _Judge:
    """Judges the runs a kept text lacks, each by its own box."""

    def __init__(self, runs: Sequence[Run], kept: frozenset[int], kept_words: Sequence[str]) -> None:
        self._runs = runs
        self._kept = kept
        self._kept_words = f" {' '.join(kept_words)} "
        self._kept_threes = set(_threes(kept_words))
        self.holds_kept: frozenset[HtmlElement] = frozenset(
            element for index in kept for element in _with_ancestors(runs[index].element)
        )
        self._inside: dict[HtmlElement, list[int]] = {}
        for index in range(len(runs)):
            if index not in kept:
                for element in self.box(index):
                    self._inside.setdefault(element, []).append(index)
        self._judged: dict[int, Judgement] = {}
        # What is asked of a box is asked once, however many runs are in it: a page can be one long box.
        self._announced = _once(self._opens_as_furniture)
        self._offers = _once(self._makes_an_offer)
        self._prose = _once(self._holds_prose)
        self._repeated_whole = _once(self._long_runs_all_repeat)
        self._links = _once(self._is_mostly_links)
        self._title = next(
            (run.words for run in runs if any(_tag(e) == "h1" for e in _with_ancestors(run.element))), None
        )

    def box(self, index: int) -> list[HtmlElement]:
        """The elements around a run that hold nothing kept, innermost first."""
        elements: list[HtmlElement] = []
        for element in _with_ancestors(self._runs[index].element):
            if element in self.holds_kept or _tag(element) in {"body", "html"}:
                break
            elements.append(element)
        return elements

    def judge(self, index: int) -> Judgement:
        if index not in self._judged:
            self._judged[index] = self._judgement(index)
        return self._judged[index]

    def _judgement(self, index: int) -> Judgement:
        run, box = self._runs[index], self.box(index)
        kind = _kind(run, box)
        if self._is_not_the_article(run, box, kind):
            return Judgement(Standing.NOT_ARTICLE, kind)
        if kind is TextKind.HEADING:
            return Judgement(self._heading_standing(index), kind)
        if self._may_be_furniture(run, box):
            # A name says furniture. Prose under it may still be the article's: a person decides.
            prose = self._prose(box[-1]) if box else _reads_as_prose(run)
            return Judgement(Standing.UNCLEAR if prose else Standing.NOT_ARTICLE, TextKind.UNCLEAR)
        if self._is_certain(run, box, kind):
            return Judgement(Standing.ARTICLE, kind, boxed=bool(box))
        return Judgement(Standing.UNCLEAR, TextKind.UNCLEAR)

    def _may_be_furniture(self, run: Run, box: Sequence[HtmlElement]) -> bool:
        return (
            any(_MAYBE_FURNITURE_NAME.search(_class_and_id(element)) for element in box)
            or any(_tag(element) == "article" for element in box)  # another article, inside this one's page
            or _BIOGRAPHY.search(run.text) is not None
            or _POINTER.match(run.text) is not None
            or (self._offers(box[-1]) if box else _OFFER.search(run.text) is not None)
        )

    def _is_not_the_article(self, run: Run, box: Sequence[HtmlElement], kind: TextKind) -> bool:
        tags = {_tag(element) for element in box}
        names = " ".join(map(_class_and_id, box))
        roles = {element.get("role") for element in box}
        return (
            bool(tags & {"nav", "form"})
            or ("footer" in tags and "blockquote" not in tags)
            or bool(roles & {"navigation", "search", "banner", "contentinfo", "doc-footnote", "doc-endnotes"})
            or "figcaption" in tags
            or "caption" in tags
            or (_FURNITURE_NAME.search(names) is not None and kind is not TextKind.POST)
            or _CAPTION_NAME.search(names) is not None
            or _KEYWORDS_NAME.search(f"{names} {_class_and_id(run.element)}") is not None
            or _FOOTNOTE_NAME.search(names) is not None
            or _LABEL.fullmatch(run.text) is not None
            or (_POINTER.match(run.text) is not None and run.row is None and not _reads_as_prose(run))
            or ("figure" in tags and _CAPTION_START.match(run.text) is not None)
            or _tag(run.element) == "text"  # a label inside a drawing
            or (
                run.row is None and _HAS_A_WORD.search(run.text) is None
            )  # a formula's pieces, a rule of dots
            or self._is_the_title(run)
            or _is_a_note(run)
            or any(map(self._announced, box))
            or self._is_a_list_of_links(run, box, kind)
            or self._repeats_the_article(run, box)
        )

    def _runs_in(self, element: HtmlElement) -> Iterator[Run]:
        return (self._runs[index] for index in self._inside[element])

    def _opens_as_furniture(self, element: HtmlElement) -> bool:
        """An element that opens with an advertisement's label or "Related stories", or takes an address."""
        first = self._runs[self._inside[element][0]]
        announced = _AD_LABEL.fullmatch(first.text) or _POINTER.match(first.text)
        return (len(self._inside[element]) > 1 and announced is not None) or (
            element.find(".//input") is not None
        )

    def _makes_an_offer(self, element: HtmlElement) -> bool:
        return any(_OFFER.search(run.text) for run in self._runs_in(element))

    def _holds_prose(self, element: HtmlElement) -> bool:
        return any(map(_reads_as_prose, self._runs_in(element)))

    def _long_runs_all_repeat(self, element: HtmlElement) -> bool:
        long = [run for run in self._runs_in(element) if len(run.words) >= _REPEAT_WORDS]
        return bool(long) and all(map(self._is_repeated, long))

    def _is_mostly_links(self, element: HtmlElement) -> bool:
        runs = list(self._runs_in(element))
        linked = sum(run.linked_away + run.linked_within for run in runs)
        return 10 * linked > 7 * sum(len(run.text) for run in runs)

    def _is_a_list_of_links(self, run: Run, box: Sequence[HtmlElement], kind: TextKind) -> bool:
        if kind is TextKind.LIST:
            # The whole list when none of it was kept; else this item of it.
            item = next(element for element in box if _tag(element) in {"li", "dt", "dd"})
            return self._links(
                next((element for element in box if _tag(element) in {"ul", "ol", "dl"}), item)
            )
        if kind is TextKind.HEADING:
            return _is_a_link(run)
        return _is_a_link(run) and (not _reads_as_sentence(run) or run.text.endswith(("...", "\u2026")))

    def _is_the_title(self, run: Run) -> bool:
        """The page's title, which the extractor reports as a hint and leaves out of the text."""
        return self._title is not None and run.words == self._title

    def _repeats_the_article(self, run: Run, box: Sequence[HtmlElement]) -> bool:
        if len(run.words) >= _REPEAT_WORDS:
            return self._is_repeated(run)
        # A quote's speaker goes with the quote it signs.
        quoted = next((e for e in box if _tag(e) in {"blockquote", "aside", "figure"}), None)
        if quoted is None:
            return False
        return self._repeated_whole(box[-1])

    def _is_repeated(self, run: Run) -> bool:
        """Said already in the kept text: word for word, or a set-off quote with a word or two changed."""
        if len(run.words) < _REPEAT_WORDS:
            return False
        if f" {' '.join(run.words)} " in self._kept_words:
            return True
        set_off = any(_tag(element) in {"blockquote", "aside", "figure"} for element in self._around(run))
        return set_off and self._share_repeated(run) >= _MOSTLY_REPEATED

    def _share_repeated(self, run: Run) -> float:
        """How much of a run the kept text says somewhere, counted in threes of words."""
        threes = _threes(run.words)
        return sum(three in self._kept_threes for three in threes) / len(threes) if threes else 0.0

    def _around(self, run: Run) -> Iterator[HtmlElement]:
        return (element for element in _with_ancestors(run.element) if element not in self.holds_kept)

    def _heading_standing(self, index: int) -> Standing:
        """A heading is the article's when the text under it is. A lone letter heads a part of an index.

        A caption or an advertisement under it is passed over; a link is not, since the heading is its list's.
        """
        if len(self._runs[index].text) < 2:
            return Standing.NOT_ARTICLE
        box = self.box(index)
        if box and any(later > index for later in self._inside[box[-1]]):
            under = [self.judge(later).standing for later in self._inside[box[-1]] if later > index]
            return next((one for one in under if one is not Standing.NOT_ARTICLE), Standing.NOT_ARTICLE)
        for later in range(index + 1, min(index + 1 + _FURTHEST_TEXT, len(self._runs))):
            if later in self._kept:
                return Standing.ARTICLE
            standing = self.judge(later).standing
            if standing is not Standing.NOT_ARTICLE:
                return standing
            if self._runs[later].linked_away:
                return Standing.NOT_ARTICLE
        return Standing.NOT_ARTICLE

    def _is_certain(self, run: Run, box: Sequence[HtmlElement], kind: TextKind) -> bool:
        if run.row is None and _is_in_a_grid(box):
            return False
        if kind in {TextKind.POST, TextKind.TABLE, TextKind.LIST}:
            return True
        if kind is TextKind.QUOTATION:
            return not _is_a_figures_own_text(box) and self._share_repeated(run) < _PARTLY_REPEATED
        if kind is TextKind.BOX:
            return self._prose(box[-1])
        return _reads_as_sentence(run) and not _is_a_link(run)


def _reads_as_sentence(run: Run) -> bool:
    least = 5 if run.text.endswith(":") else 3
    return len(run.words) >= least and _SENTENCE_END.search(run.text) is not None


def _is_a_link(run: Run) -> bool:
    return 10 * run.linked_away > 7 * len(run.text)


def _is_a_note(run: Run) -> bool:
    """A footnote in a list of them: it opens with its number, linked back to the place it notes."""
    first = next((e for e in run.element.iter("a") if (e.get("href") or "").startswith("#")), None)
    number = "".join(str(piece) for piece in first.itertext()).strip() if first is not None else ""
    return bool(number) and _NOTE_NUMBER.fullmatch(number) is not None and run.text.startswith(number)


def _is_in_a_grid(box: Sequence[HtmlElement]) -> bool:
    """Inside a table that is not read row by row, and is not one framed cell: its words are fragments."""
    table = next((element for element in box if _tag(element) == "table"), None)
    return table is not None and any(
        sum(_tag(cell) in {"td", "th"} for cell in row) >= 2 for row in table.iter("tr")
    )


def _is_a_figures_own_text(box: Sequence[HtmlElement]) -> bool:
    """Text in a figure that shows something else, such as a description under a chart."""
    if any(_tag(element) == "blockquote" for element in box):
        return False
    figure = next((element for element in box if _tag(element) == "figure"), None)
    return figure is not None and any(
        _tag(inside) in {"figcaption", "img", "table"} for inside in figure.iter()
    )


def _with_ancestors(element: HtmlElement) -> Iterator[HtmlElement]:
    yield element
    yield from element.iterancestors()


def _kind(run: Run, box: Sequence[HtmlElement]) -> TextKind:
    # Words set straight into an element that holds kept text are of that element's kind.
    around = box or [run.element]
    tags = [_tag(element) for element in around]
    names = " ".join(map(_class_and_id, around))
    if _POST_NAME.search(names):
        return TextKind.POST
    if run.row is not None:
        return TextKind.TABLE
    if _HEADINGS.intersection(tags):
        return TextKind.HEADING
    if "blockquote" in tags or _QUOTE_NAME.search(names):
        return TextKind.QUOTATION
    if box and {"li", "dt", "dd"}.intersection(tags):
        return TextKind.LIST
    if "figure" in tags:
        return TextKind.QUOTATION
    if {"aside", "svg", "foreignobject", "table"}.intersection(tags):
        return TextKind.BOX
    return TextKind.PARAGRAPH


# --------------------------------------------------------------------------------------------
# The check
# --------------------------------------------------------------------------------------------


class PageTextPassageCheck:
    """The :class:`~debate_core.application.ports.passage_check.PassageChecker` for stored web pages."""

    def check(self, raw: bytes, *, content_type: str | None, text: str, start: int, end: int) -> PassageCheck:
        try:
            if document_kind_of(raw, content_type) is not DocumentKind.HTML:
                return PassageCheck(uncheckable=Uncheckable.NOT_A_WEB_PAGE)
            tree = parse_page(decode_page(raw, content_type))
        except UnsupportedContentType:
            return PassageCheck(uncheckable=Uncheckable.NOT_A_WEB_PAGE)
        except ExtractionError:
            return PassageCheck(uncheckable=Uncheckable.PAGE_UNREADABLE)
        reading = read_page(tree, text)
        before = len(words_of(text[:start]))
        passage = range(before, before + len(words_of(text[start:end])))
        on_page = [at for at, at_kept in reading.matched.items() if at_kept in passage]
        if not on_page or len(on_page) < _LEAST_LINED_UP * len(passage):
            return PassageCheck(uncheckable=Uncheckable.PAGE_DOES_NOT_MATCH)
        return PassageCheck(missing=tuple(_missing(reading, range(min(on_page), max(on_page) + 1))))


def _missing(reading: PageReading, passage: range) -> Iterator[MissingText]:
    for index, run in enumerate(reading.runs):
        if index in reading.kept:
            for words in _unmatched_stretches(reading, run, passage):
                yield MissingText(TextKind.WORDS, len(words), words[:_LONGEST_OPENING])
        elif run.first_word in passage and reading.judged[index].standing is not Standing.NOT_ARTICLE:
            yield MissingText(reading.judged[index].kind, len(run.text), run.text[:_LONGEST_OPENING])


def _unmatched_stretches(reading: PageReading, run: Run, passage: range) -> Iterator[str]:
    stretch: list[str] = []
    for at in _positions(run):
        if at in passage and at not in reading.matched:
            stretch.append(reading.words[at])
        elif stretch:
            yield " ".join(stretch)
            stretch = []
    if stretch:
        yield " ".join(stretch)


# --------------------------------------------------------------------------------------------
# Putting text back
# --------------------------------------------------------------------------------------------


def put_back(tree: HtmlElement, paragraphs: Sequence[str]) -> tuple[str, ...]:
    """`paragraphs`, unchanged and in order, with the article's text they lack put back between them.

    A run goes in only when it is judged `ARTICLE`, the article's kept prose stands before and after it in
    the same part of the page (:func:`_is_among`), and the kept runs on each side are two different
    paragraphs: nothing is put inside a paragraph.
    """
    reading = read_page(tree, "\n\n".join(paragraphs))
    paragraph_of = [index for index, text in enumerate(paragraphs) for _ in words_of(text)]
    prose: dict[HtmlElement, list[int]] = {}
    for index in sorted(reading.kept):
        if _reads_as_prose(reading.runs[index]):
            for element in _with_ancestors(reading.runs[index].element):
                prose.setdefault(element, []).append(index)
    after: dict[int, list[str]] = {}
    on_page = sorted(reading.matched)
    for index, judgement in sorted(reading.judged.items()):
        if judgement.standing is not Standing.ARTICLE or not _is_among(
            prose, reading, index, boxed=judgement.boxed or judgement.kind is not TextKind.POST
        ):
            continue
        # The kept words on each side. `_is_among` found prose on both, so there are some.
        place = bisect.bisect_left(on_page, reading.runs[index].first_word)
        before, following = (paragraph_of[reading.matched[at]] for at in on_page[place - 1 : place + 1])
        if before < following:
            after.setdefault(before, []).append(reading.runs[index].text)
    filled: list[str] = []
    for index, text in enumerate(paragraphs):
        filled.append(text)
        filled.extend(after.get(index, ()))
    return tuple(filled)


def _is_among(
    prose: Mapping[HtmlElement, Sequence[int]], reading: PageReading, index: int, *, boxed: bool
) -> bool:
    """Whether a run stands between the article's own paragraphs, in the same part of the page.

    From the first element around it that holds kept text, the way up to one with prose on both sides may
    pass only an article's own divisions. A strip of links to other articles is behind a `div` or two.
    The rest of a post the extractor kept part of (`boxed` false) is where that part is.
    """
    for element in _with_ancestors(reading.runs[index].element):
        around = prose.get(element, ())
        if around and around[0] < index < around[-1]:
            return True
        if boxed and element in reading.holds_kept and _tag(element) not in _DIVISIONS:
            return False
    return False
