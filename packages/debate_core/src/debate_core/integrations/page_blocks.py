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
until its reader clicks, nor words in a picture or a frame.

A formula and a raised number (:mod:`~debate_core.integrations.page_formulas`) are not compared word by word,
because each version of the extractor writes them its own way. :func:`_missing_signs` looks for each between
the words around it, in any form, and names one that is not there. It names one that plain characters cannot
say, and a raised number that may be a note, whatever is there: a person has to look.

## Judging a run nothing matched

Its *box* is the largest element around it that holds nothing the extractor kept, so a name on a wrapper
around the whole article says nothing about it. The coach's answers of 2026-12-25 then give one of three:

* `ARTICLE`: boxed stories, sidebars, epigraphs, pull quotes that say something new, tables, headings,
  posts, lists and paragraphs. The extractor puts these back, and the check names them.
* `NOT_ARTICLE`: advertisements, sign-up forms, related links, navigation, bylines, tags, captions,
  footnotes, and a quote that repeats the article. Neither puts them in nor names them.
* `UNCLEAR`: prose in a box named like furniture, or furniture that reads like prose: a box that asks its
  reader to do something, states a licence, or is about the page's author. It is never put in, and the
  check always names it: a person decides.

A page may hold one box twice, for phones and for wide screens. One copy is put in, or
named (:class:`_Copies`).

A stretch of the page too long to compare (:class:`~debate_core.retrieval.passage_check.Alignment`) is judged
not at all: nothing in it is put in, and a passage that touches it cannot be checked.
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence, Set
from dataclasses import dataclass, field, replace
from enum import Enum, auto
from itertools import pairwise
from typing import Final, cast

from debate_core.integrations.document_marks import Mark, MarkKind
from debate_core.integrations.marks import (
    A_MARK,
    LONGEST_OPENING,
    MarkSearch,
    PlacedMark,
    words_and_marks,
)
from debate_core.integrations.page_formulas import is_written_formula, mark_number, mark_page
from debate_core.integrations.page_markup import HtmlElement, decode_page, parse_page
from debate_core.integrations.page_notes import FOOTNOTE_NAME, is_a_note_inside_a_sentence, is_hidden
from debate_core.integrations.page_pdf import may_be_only_an_abstract
from debate_core.integrations.page_places import Places
from debate_core.integrations.pdf_passage import marks_a_card_lacks
from debate_core.retrieval.extraction import (
    DocumentKind,
    ExtractionError,
    UnsupportedContentType,
    document_kind_of,
)
from debate_core.retrieval.json_ld import json_ld_nodes
from debate_core.retrieval.passage_check import (
    MissingText,
    PassageCheck,
    TextKind,
    Uncheckable,
    align_words,
    word_places,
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
        "font", "i", "img", "ins", "kbd", "mark", "nobr", "picture", "q", "rb", "rt", "ruby", "s",
        "samp", "small", "span", "strike", "strong", "sub", "sup", "time", "tspan", "tt", "u", "var", "wbr",
    }
)  # fmt: skip
_SPAN_PARAGRAPHS: Final = frozenset({"ltx_p", "ltx_para"})
"""LaTeXML (ar5iv and arXiv's own HTML) writes the paragraphs of a text box as spans."""
_DIVISIONS: Final = frozenset({"section", "ul", "ol", "dl", "li", "dd", "blockquote", "p", "span"})
"""What an article is divided into, and a strip of links to other articles is not."""
_HEADINGS: Final = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})

_PARTS_OF_A_BOX: Final = _HEADINGS | {"p", "header", "hgroup", "li", "dt", "dd"}

_SENTENCE_WORDS: Final = 12
_REPEAT_WORDS: Final = 6
_MOSTLY_REPEATED: Final = 0.8
"""A set-off quote with this share of its threes of words in the article repeats it."""
_PARTLY_REPEATED: Final = 0.5
"""One with this share may say something new or may not: a person decides."""
_MOST_PLACES: Final = 500
"""How many places in the kept text one run is looked for in."""
_LEAST_LINED_UP: Final = 0.9
"""The share of a passage's words its page must show, in order, before their comparison means anything."""
_FURTHEST_TEXT: Final = 12
"""How many captions and advertisements may stand between a heading and the text under it."""
_LONGEST_CELL: Final = 600
_LEAST_HIDDEN_ARTICLE: Final = 1500


def _names(*words: str) -> re.Pattern[str]:
    """One of `words` on its own among a class's and an id's. None may open with `\\w*`: `_` is a letter to
    it and a separator here, so a long name would be read again from each of its separators."""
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
_CAPTION_NAME: Final = re.compile(
    r"caption|figure-description(?:$|[\s_-])|(?:^|[\s_-])credits?(?:$|[\s_-])", re.IGNORECASE
)
_KEYWORDS_NAME: Final = re.compile(r"keywords?(?:$|[\s_-])", re.IGNORECASE)
_POST_NAME: Final = _names(
    "twitter-tweet", "instagram-media", "bluesky-embed", "mastodon-embed", "tiktok-embed"
)
_QUOTE_NAME: Final = _names(r"pull-?quotes?", "blockquote", "epigraph")

_LABEL: Final = re.compile(
    r"(?:advertisement|sponsored|sponsor message|share( this)?( article| story)?|subscribe|related|"
    r"read more|see more|copy link|print|email|facebook|twitter|x|linkedin|back to top|\d+ ?min(ute)? read|"
    r"loading( \w+){0,2}|image|photo|close|full size image|show (more|less)|"
    r"(story continues|downloads?|listen|follow|link copied|skip|toggle|expand)\b.*)",
    re.IGNORECASE,
)
"""What a button says. A sentence may open the same way, and is not left out for it.

Held against a run without the signs around its words: two `\\W*` over one row of dots take its square."""
_NOTICE: Final = re.compile(
    r"this page (?:is |was )?(?:intentionally )?left blank|you need (?:to enable )?javascript\b.*",
    re.IGNORECASE,
)
"""Said by the page about itself, in a sentence or not."""
_AD_LABEL: Final = re.compile(
    r"advertisement|advertising|sponsored( content)?|sponsor message|paid (post|content)",
    re.IGNORECASE,
)
_POINTER: Final = re.compile(
    r"\W*(?:(?:read|watch|listen|see also|related|more|also read|read (?:more|also|next)|recommended|"
    r"keywords?|tags?|topics?|filed under)\s*[:|\u2014]|sign up|subscribe|this article is part of|"
    r"(?:recommended|related|popular) (?:stories|articles|reading|posts|content|research)|more (?:on|from)\b|"
    r"about the authors?\b|further reading|most (?:popular|read)|how to cite|cite (?:as|this)\b|"
    r"(?:received|accepted|published|updated|revised|last updated|first published)\b[^.]{0,40}\d{4}\W*$|"
    r"(?:apa|mla|bluebook|chicago|harvard|bibtex)\W*$)",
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
_ASKS_THE_READER: Final = re.compile(
    # Said to the reader, so it opens a sentence. "You" alone says nothing: a quote may say it.
    r"(?:^|[.!?:;\u2026][\"'\u201d\u2019)]*\s+|\bplease\s+|\b(?:and|or|to)\s+(?=donate|subscribe))[\"'\u201c\u2018(]*(?:"
    r"open (?:an?|your) (?:[\w-]+ ){0,3}account\b|donate\b|subscribe\b|"
    r"give (?:today|now|monthly|generously|what you can|to (?:us|our)\b)|contribute (?:today|now|to our)\b|"
    r"join (?:us|now|today|our|the (?:conversation|discussion))\b|"
    r"write (?:to )?(?:us|our|the (?:editors?|newsroom|reporters?))\b|"
    r"(?:e-?mail|contact|call|text|tell|follow|help|support|message) (?:us|our)\b|"
    r"send (?:us|your|(?:a |any )?tips?)\b|support (?:independent|local|quality|nonprofit|public) |"
    r"become an? (?:[\w-]+ )?(?:member|subscriber|supporter|donor|sponsor|patron)\b|"
    r"get (?:involved|started|in touch|your)\b|click (?:here|the|on)\b|let us know\b|share your\b|"
    r"(?:learn|find out|read|discover) more\b|take (?:our|the) (?:survey|poll|quiz)\b|"
    r"(?:apply|book|buy|call|claim|download|enroll?|get|order|register|reserve|rsvp|save|shop|start|switch|"
    r"try|visit)\b[^.!?]{0,80}\b(?:today|now|free|online)\b)"
    # Said about the reader and the page, wherever it stands.
    r"|\b(?:do you have|have you got|got|have) (?:an? |any )?(?:news |story )?(?:tips?|story idea)\b|"
    r"\b(?:readers|people|listeners|viewers|supporters|members|donors) like you\b|"
    r"\byour (?:support|donations?|gifts?|contributions?|subscription) "
    r"(?:are|fund|help|is|keep|make|power|will)|"
    r"\bmake an? (?:[\w-]+ ){0,2}(?:donation|gift|contribution)\b|"
    r"\btax.deductible (?:contribution|donation|gift)|"
    r"\b(?:contributions?|donations?|gifts?)\b[^.!?]{0,60}\btax.deductible\b|"
    r"\bour (?:reporting|journalism|newsroom) (?:is|depends|relies|needs|costs)\b|"
    r"\bterms (?:and conditions )?apply(?=\W*$|[.!;*])|"
    r"\w@\w[\w-]*\.\w",
    re.IGNORECASE,
)
"""A box that asks its reader to do something for the page or a seller: open, give, join, write to us."""
_LICENCE: Final = re.compile(
    r"\bcreative commons\b|\bcc[ -]by\b|"
    r"\blicen[sc]ed under\b|\b(?:available|distributed|published|released|shared) under\b[^.!?]{0,60}"
    r"\b(?:attribution|licen[sc]e)\b|"
    r"\ball rights reserved\b|\u00a9|\(c\) ?\d{4}|\bcopyright (?:\(c\)|\d{4}|by|of)\b|"
    r"\brepublish|\breprinted (?:with|by|from|courtesy)\b|"
    r"(?:^\W*|\b(?:adapted|appears|excerpted|photo|printed|published|reproduced|used)\b[^.!?]{0,40}\s)"
    r"(?:with|by) permission\b|"
    r"\b(?:no part of (?:it|this)|(?:our|this) (?:article|content|essay|material|page|piece|post|report|"
    r"story|text|work))\b[^.!?]{0,60}\bmay (?:not |only )?be (?:copied|reproduced|reprinted|reused|shared)\b|"
    r"\b(?:this (?:article|essay|excerpt|piece|post|report|story|version)|"
    r"(?:an?|the) (?:[\w-]+ ){0,2}version(?: of this (?:article|essay|piece|post|report|story))?) "
    r"(?:(?:was|is|has been|first|originally) ){0,3}(?:appeared|published)\b|"
    r"\b(?:article|essay|piece|post|report|story) (?:(?:was|is) )?(?:first|originally) "
    r"(?:appeared|published)\b|"
    r"(?:^|[.!?]\s+)(?:first|originally) (?:appeared|published)\b",
    re.IGNORECASE,
)
"""What a page says of its own rights: a licence's name, or what may be done with "this article"."""
_NAME: Final = r"[A-Z][\w.\u2019'-]*(?: [A-Z][\w.\u2019'-]*){1,3}"
_ON_THE_STAFF: Final = re.compile(
    rf"^\W*(?:By )?{_NAME},? (?:is (?:an?|the|our) (?:[\w\u2019'-]+,? ){{0,8}}(?:author|columnist|"
    r"correspondent|editor|fellow|journalist|lecturer|producer|professor|reporter|researcher|writer)\b|"
    r"(?:covers|edits|reports (?:for|on)|writes (?:about|for|on)) "
    r"(?!(?:[\w-]+ ){0,3}(?:\d|(?:all|dozens?|each|every|half|hundreds?|many|millions?|most|quarter|share|"
    r"thousands?|third|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|\w+ty)\b)))|"
    r"\bjoined (?:the|our) (?:[\w-]+ ){0,3}"
    r"(?:bureau|desk|magazine|newspaper|newsroom|paper|publication|site|staff|"
    r"station)\b|\b(?:his|her|their) (?:reporting|work|writing) has appeared\b|\bcan be reached at\b|"
    r"\b[Ff]ollow (?:him|her|them) (?:on|at)\b"
)
"""What a page says of its own author, whatever name it gives them. An author's beat is not a number: an
agency "reports on forty strikes", and a plan "covers a third of those patients"."""
_LONGEST_FURNITURE: Final = 150
"""Words in the largest box read as one piece of furniture: a longer one is judged a part at a time."""
_LONGEST_AUTHOR_NAME: Final = 5
_AUTHOR_META: Final = frozenset(
    {"author", "article:author", "parsely-author", "sailthru.author", "dc.creator"}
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
    written: str = ""
    """`text`, with the characters in it that hold a :class:`~debate_core.integrations.page_places.Places`."""
    row: HtmlElement | None = None
    linked_away: int = 0
    """How many of its characters are links that leave the page."""
    linked_within: int = 0
    first_word: int = 0
    marks: list[PlacedMark] = field(default_factory=list[PlacedMark])
    is_formula: bool = False
    """Whether a formula is all it says: one on a line of its own, its number beside it or not."""


@dataclass(frozen=True, slots=True)
class Judgement:
    standing: Standing
    kind: TextKind
    boxed: bool = True
    """False for words set straight into an element the kept text partly holds."""
    repeated: bool = False
    """The kept text says it already, which is why it is not the article's."""


@dataclass(frozen=True, slots=True)
class PageReading:
    """A page's runs, which of their words the kept text holds, and a judgement of each run it lacks."""

    runs: list[Run]
    words: list[str]
    matched: dict[int, int]
    kept: frozenset[int]
    """The runs the kept text holds, by position in `runs`."""
    judged: dict[int, Judgement]
    """A judgement of every run the kept text lacks, and of none that was not compared."""
    holds_kept: frozenset[HtmlElement]
    """Every element with a kept run inside it, or one that was not compared."""
    not_compared: tuple[range, ...]
    """Stretches of the kept words that were not compared with the page."""


# --------------------------------------------------------------------------------------------
# The page's runs
# --------------------------------------------------------------------------------------------


def _tag(element: HtmlElement) -> str | None:
    tag = cast(object, element.tag)  # a comment's tag is a function; the stubs say str
    return tag.rpartition("}")[2].lower() if isinstance(tag, str) else None


def _class_and_id(element: HtmlElement) -> str:
    return f"{element.get('class') or ''} {element.get('id') or ''}"


def _text_length(element: HtmlElement) -> int:
    return sum(len(str(piece)) for piece in element.itertext())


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

    def __init__(self, article_length: int, marks: Sequence[Mark], places: Places | None) -> None:
        self._marks = marks
        self._places = places
        self._shell = max(_LEAST_HIDDEN_ARTICLE, article_length // 2)
        self.runs: list[Run] = []
        self._data_tables: dict[HtmlElement, bool] = {}
        self._start()

    def _start(self, owner: HtmlElement | None = None) -> None:
        self._pieces: list[str] = []
        self._compared: list[str] = []
        self._placed: list[Mark] = []
        self._beside_formulas: list[str] = []
        self._has_formula = False
        self._owner = owner
        self._away = self._within = 0

    def _flush(self, row: HtmlElement | None = None) -> None:
        written = " ".join("".join(self._pieces).split())
        text = self._places.without(written) if self._places is not None else written
        if (text or self._placed) and self._owner is not None:
            words, marks = words_and_marks("".join(self._compared), self._placed)
            beside = "".join(self._beside_formulas)
            self.runs.append(
                Run(
                    text=text,
                    written=written,
                    words=words,
                    marks=marks,
                    is_formula=self._has_formula and _HAS_A_WORD.search(beside) is None,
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
        self._compared.append(text)
        if formula:
            self._has_formula = True
        else:
            self._beside_formulas.append(text)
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
        if is_hidden(element) and _text_length(element) < self._shell:
            return
        if tag == "a":
            link = (element.get("href") or "").strip()
        formula = formula or is_written_formula(element)
        number = mark_number(element)
        if tag in _INLINE and is_a_note_inside_a_sentence(element):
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
        if number is not None:
            self._add_mark(self._marks[number], element)
        if starts_row:
            self._flush(row=element)
        elif block and row is not None:
            self._pieces.append(" ")
            self._compared.append(" ")
        elif block:
            self._flush()

    def _add_mark(self, mark: Mark, owner: HtmlElement) -> None:
        self._owner = self._owner if self._owner is not None else owner
        self._placed.append(mark)
        self._pieces.append(mark.shown)
        self._compared.append(A_MARK)
        self._has_formula = self._has_formula or mark.is_formula

    def _in_data_table(self, row: HtmlElement) -> bool:
        table = next((above for above in row.iterancestors() if _tag(above) == "table"), None)
        if table is None:
            return False
        if table not in self._data_tables:
            self._data_tables[table] = _is_data_table(table)
        return self._data_tables[table]


def _runs_of(
    tree: HtmlElement, article_length: int, marks: Sequence[Mark], places: Places | None
) -> list[Run]:
    body = tree.find("body")
    reader = _Reader(article_length, marks, places)
    reader.walk(body if body is not None else tree)
    position = 0
    for run in reader.runs:
        run.first_word = position
        position += len(run.words)
    return reader.runs


# --------------------------------------------------------------------------------------------
# Judging what the kept text lacks
# --------------------------------------------------------------------------------------------


def read_page(
    tree: HtmlElement, kept_text: str, marks: Sequence[Mark] = (), places: Places | None = None
) -> PageReading:
    """`tree`'s runs lined up with `kept_text`, and a judgement of every run it does not hold.

    `marks` are :func:`~debate_core.integrations.page_formulas.mark_page`'s, of a tree it has marked.
    `places` are the ones that stand in `tree` and in `kept_text`, if any do.
    """
    runs = _runs_of(tree, len(kept_text), marks, places)
    words = [word for run in runs for word in run.words]
    kept_words = words_of(kept_text)
    aligned = align_words(words, kept_words)
    matched = aligned.matched
    _settle_openings(runs, words, matched)
    kept = frozenset(
        index
        for index, run in enumerate(runs)
        if run.words and 2 * sum(at in matched for at in _positions(run)) >= len(run.words)
    )
    unknown = _touching(runs, [in_page for in_page, _ in aligned.not_compared]) - kept
    _settle_strays(runs, kept | unknown, words, matched)
    judge = _Judge(runs, kept, unknown, kept_words, _authors_of(tree))
    return PageReading(
        runs=runs,
        words=words,
        matched=matched,
        kept=kept,
        judged=judge.judge_all(),
        holds_kept=judge.holds_kept,
        not_compared=tuple(in_kept for _, in_kept in aligned.not_compared),
    )


def _touching(runs: Sequence[Run], stretches: Sequence[range]) -> frozenset[int]:
    """The runs with a word in one of `stretches`, or with no words and a place at its edge."""
    first_words = [run.first_word for run in runs]
    touching: set[int] = set()
    for stretch in stretches:
        opens_in = max(bisect.bisect_right(first_words, stretch.start) - 1, 0)
        for index in range(opens_in, bisect.bisect_right(first_words, stretch.stop)):
            run = runs[index]
            if not run.words or (run.first_word < stretch.stop and _positions(run).stop > stretch.start):
                touching.add(index)
    return frozenset(touching)


def _settle_openings(runs: Sequence[Run], words: Sequence[str], matched: dict[int, int]) -> None:
    """Give a paragraph, or a heading, back the words a box before it took by saying the same.

    Kept: "Costs" and its section. The page has a sidebar headed "Costs" before that section, so the one
    "Costs" lines up with either. It is the sidebar's when the sidebar is not in the text, which shows in
    where the two stand: a box of its own around the first, the kept text around the second.
    """
    run_at = [index for index, run in enumerate(runs) for _ in run.words]
    page_of = {at_kept: at for at, at_kept in matched.items()}

    def move(at: int, to: int) -> None:
        page_of[matched[at]] = to
        matched[to] = matched.pop(at)

    # From the end, so that a word settled in its place settles the one before it.
    for at_kept in sorted(page_of, reverse=True):
        at, following = page_of[at_kept], page_of.get(at_kept + 1)
        if following is None or following - 1 <= at or words[following - 1] != words[at]:
            continue
        ours, theirs = run_at[at], run_at[following - 1]
        if ours == theirs or following - 1 in matched:
            continue
        opens = _positions(runs[ours])
        if theirs == run_at[following]:
            if at == opens.start or at - 1 not in matched:
                move(at, following - 1)
        elif (
            runs[ours].words == runs[theirs].words
            and all(word in matched for word in opens)
            and _heads_a_box(runs, ours, following=run_at[following])
        ):
            for step in range(len(opens)):
                move(opens.stop - 1 - step, following - 1 - step)


def _heads_a_box(runs: Sequence[Run], index: int, *, following: int) -> bool:
    """Whether a run and the one after it share an element that holds neither kept neighbour."""
    beside = {index - 1, following} if index else {following}
    outside = {element for near in beside for element in _with_ancestors(runs[near].element)}
    after = set(_with_ancestors(runs[index + 1].element)) - outside
    return any(element in after for element in _with_ancestors(runs[index].element))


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


def _once[Answer](answer: Callable[[HtmlElement], Answer]) -> Callable[[HtmlElement], Answer]:
    answers: dict[HtmlElement, Answer] = {}

    def ask(element: HtmlElement) -> Answer:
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


def _authors_of(tree: HtmlElement) -> frozenset[tuple[str, ...]]:
    """The names a page gives its author, as words: in its head, its markup's data, and its bylines."""
    named = [
        meta.get("content") or ""
        for meta in tree.iter("meta")
        if (meta.get("name") or meta.get("property") or "").lower() in _AUTHOR_META
    ]
    for node in json_ld_nodes(
        script.text
        for script in tree.iter("script")
        if (script.get("type") or "").strip().lower() == "application/ld+json" and script.text
    ):
        authors: object = node.get("author")
        for author in cast(list[object], authors) if isinstance(authors, list) else [authors]:
            name = cast(dict[str, object], author).get("name") if isinstance(author, dict) else author
            named.append(name if isinstance(name, str) else "")
    named.extend(
        "".join(str(piece) for piece in link.itertext())
        for link in tree.iter("a")
        if "author" in (link.get("rel") or "").split()
    )
    names = (tuple(words_of(name.strip().removeprefix("By "))) for name in named)
    return frozenset(name for name in names if 2 <= len(name) <= _LONGEST_AUTHOR_NAME)


class _Judge:
    """Judges the runs a kept text lacks, each by its own box."""

    def __init__(
        self,
        runs: Sequence[Run],
        kept: frozenset[int],
        unknown: frozenset[int],
        kept_words: Sequence[str],
        authors: frozenset[tuple[str, ...]],
    ) -> None:
        self._runs = runs
        self._kept = kept
        self._unknown = unknown
        self._kept_words = kept_words
        self._kept_threes: dict[tuple[str, ...], list[int]] = {}
        """Each three words of the kept text in a row, and where they are."""
        for at, three in enumerate(_threes(kept_words)):
            self._kept_threes.setdefault(three, []).append(at)
        self._authors = authors
        self.holds_kept: frozenset[HtmlElement] = frozenset(
            element for index in kept | unknown for element in _with_ancestors(runs[index].element)
        )
        self._lacking = [index for index in range(len(runs)) if index not in kept and index not in unknown]
        self._inside: dict[HtmlElement, list[int]] = {}
        for index in self._lacking:
            for element in self.box(index):
                self._inside.setdefault(element, []).append(index)
        self._judged: dict[int, Judgement] = {}
        self._under: dict[HtmlElement, Standing] = {}
        """What the nearest run judged so far in a box is, passing over what is not the article's."""
        # What is asked of an element is asked once, however many runs are in it: a page can be one long
        # box, and an element's name or its table can be longer than the page's text.
        self._announced = _once(self._opens_as_furniture)
        self._pointed = _once(self._opens_with_a_pointer)
        self._offers = _once(self._makes_an_offer)
        self._prose = _once(self._holds_prose)
        self._links = _once(self._is_mostly_links)
        self._is_small = _once(self._holds_few_words)
        self._doubtful = _once(self._asks_or_licenses_or_introduces)
        self._grid = _once(_is_a_grid)
        self._shows_something = _once(_is_a_figure_of_something)
        self._note_number = _once(_number_linked_back)
        self._called = {
            pattern: _once(_is_called(pattern))
            for pattern in (
                _FURNITURE_NAME, _MAYBE_FURNITURE_NAME, _CAPTION_NAME, FOOTNOTE_NAME, _KEYWORDS_NAME,
                _POST_NAME, _QUOTE_NAME,
            )
        }  # fmt: skip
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

    def judge_all(self) -> dict[int, Judgement]:
        """Every run the kept text lacks, judged. Last first: a heading is judged by what comes after it."""
        for index in reversed(self._lacking):
            box = self.box(index)
            judgement = self._judged[index] = self._judgement(index, box)
            if box and judgement.standing is not Standing.NOT_ARTICLE:
                self._under[box[-1]] = judgement.standing
        return self._judged

    def _judgement(self, index: int, box: Sequence[HtmlElement]) -> Judgement:
        run = self._runs[index]
        kind = self._kind(run, box)
        if self._is_not_the_article(run, box, kind):
            return Judgement(Standing.NOT_ARTICLE, kind)
        if self._is_repeated(run):
            return Judgement(Standing.NOT_ARTICLE, kind, repeated=True)
        if kind is TextKind.HEADING:
            return Judgement(self._heading_standing(index, box), kind)
        if self._may_be_furniture(run, box):
            # A name says furniture. Prose under it may still be the article's: a person decides.
            prose = self._prose(box[-1]) if box else _reads_as_prose(run)
            return Judgement(Standing.UNCLEAR if prose else Standing.NOT_ARTICLE, TextKind.UNCLEAR)
        if self._is_doubtful(run, box, kind) or not self._is_certain(run, box, kind):
            return Judgement(Standing.UNCLEAR, TextKind.UNCLEAR)
        return Judgement(Standing.ARTICLE, kind, boxed=bool(box))

    def _is_called(self, pattern: re.Pattern[str], elements: Iterable[HtmlElement]) -> bool:
        return any(map(self._called[pattern], elements))

    def _kind(self, run: Run, box: Sequence[HtmlElement]) -> TextKind:
        # Words set straight into an element that holds kept text are of that element's kind.
        around = box or [run.element]
        tags = [_tag(element) for element in around]
        if self._is_called(_POST_NAME, around):
            return TextKind.POST
        if run.row is not None:
            return TextKind.TABLE
        if run.is_formula:
            return TextKind.FORMULA
        if _HEADINGS.intersection(tags):
            return TextKind.HEADING
        if "blockquote" in tags or self._is_called(_QUOTE_NAME, around):
            return TextKind.QUOTATION
        if box and {"li", "dt", "dd"}.intersection(tags):
            return TextKind.LIST
        if "figure" in tags:
            return TextKind.QUOTATION
        if {"aside", "svg", "foreignobject", "table"}.intersection(tags):
            return TextKind.BOX
        return TextKind.PARAGRAPH

    def _is_doubtful(self, run: Run, box: Sequence[HtmlElement], kind: TextKind) -> bool:
        """In a small box that asks its reader for something, states a licence, or is about the author.

        A post shown in the article says what its writer said, whoever it asks.
        """
        if kind is TextKind.POST:
            return False
        small = [element for element in box if self._is_small(element)]
        return self._doubtful(small[-1]) if small else self._is_doubtful_in_itself(run)

    def _is_doubtful_in_itself(self, run: Run) -> bool:
        return (
            _ASKS_THE_READER.search(run.text) is not None
            or _LICENCE.search(run.text) is not None
            or _ON_THE_STAFF.search(run.text) is not None
            or any(tuple(run.words[: len(name)]) == name for name in self._authors)
        )

    def _asks_or_licenses_or_introduces(self, element: HtmlElement) -> bool:
        return any(map(self._is_doubtful_in_itself, self._runs_in(element)))

    def _holds_few_words(self, element: HtmlElement) -> bool:
        return sum(len(run.words) for run in self._runs_in(element)) <= _LONGEST_FURNITURE

    def _may_be_furniture(self, run: Run, box: Sequence[HtmlElement]) -> bool:
        return (
            self._is_called(_MAYBE_FURNITURE_NAME, box)
            or any(_tag(element) == "article" for element in box)  # another article, inside this one's page
            or _BIOGRAPHY.search(run.text) is not None
            or _opens_like_a_button_or_a_pointer(run)
            or any(map(self._pointed, box))
            or (self._offers(box[-1]) if box else _OFFER.search(run.text) is not None)
        )

    def _is_not_the_article(self, run: Run, box: Sequence[HtmlElement], kind: TextKind) -> bool:
        tags = {_tag(element) for element in box}
        roles = {element.get("role") for element in box}
        bare = _without_signs_around(run.text)
        return (
            bool(tags & {"nav", "form"})
            or ("footer" in tags and "blockquote" not in tags)
            or bool(roles & {"navigation", "search", "banner", "contentinfo", "doc-footnote", "doc-endnotes"})
            or "figcaption" in tags
            or "caption" in tags
            or (kind is not TextKind.POST and self._is_called(_FURNITURE_NAME, box))
            or self._is_called(_CAPTION_NAME, box)
            or self._is_called(_KEYWORDS_NAME, (*box, run.element))
            or self._is_called(FOOTNOTE_NAME, box)
            or (not bare and not run.is_formula)
            or _NOTICE.fullmatch(bare) is not None
            or (_opens_like_a_button_or_a_pointer(run) and not _reads_as_sentence(run))
            or ("figure" in tags and _CAPTION_START.match(run.text) is not None)
            or _tag(run.element) == "text"  # a label inside a drawing
            or (
                run.row is None and not run.is_formula and _HAS_A_WORD.search(run.text) is None
            )  # a rule of dots
            or self._is_the_title(run)
            or self._is_a_note(run)
            or any(map(self._announced, box))
            or self._is_a_list_of_links(run, box, kind)
        )

    def _runs_in(self, element: HtmlElement) -> Iterator[Run]:
        return (self._runs[index] for index in self._inside[element])

    def _opens_as_furniture(self, element: HtmlElement) -> bool:
        """An element that opens with an advertisement's label or "Related stories", or takes an address."""
        first = self._runs[self._inside[element][0]]
        announced = _AD_LABEL.fullmatch(_without_signs_around(first.text)) is not None or (
            _POINTER.match(first.text) is not None and not _reads_as_sentence(first)
        )
        return (len(self._inside[element]) > 1 and announced) or element.find(".//input") is not None

    def _opens_with_a_pointer(self, element: HtmlElement) -> bool:
        """An element whose first words are a pointer's, in a sentence: "More from the same files shows"."""
        return _POINTER.match(self._runs[self._inside[element][0]].text) is not None

    def _makes_an_offer(self, element: HtmlElement) -> bool:
        return any(_OFFER.search(run.text) for run in self._runs_in(element))

    def _holds_prose(self, element: HtmlElement) -> bool:
        return any(map(_reads_as_prose, self._runs_in(element)))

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

    def _is_repeated(self, run: Run) -> bool:
        """Said already in the kept text: word for word, or a set-off quote with a word or two changed."""
        if len(run.words) < _REPEAT_WORDS or run.row is not None:
            return False  # two tables may share a row; one that is on the page twice is a copy (`_Copies`)
        if self._is_said_word_for_word(run.words):
            return True
        set_off = any(_tag(element) in {"blockquote", "aside", "figure"} for element in self._around(run))
        return set_off and self._share_repeated(run) >= _MOSTLY_REPEATED

    def _places(self, words: Sequence[str]) -> tuple[Sequence[int], int]:
        """Where the kept text has the three words in a row that it has least, and their place in `words`."""
        found = [self._kept_threes.get(three, ()) for three in _threes(words)]
        offset = min(range(len(found)), key=lambda at: len(found[at]))
        return found[offset], offset

    def _is_said_word_for_word(self, words: Sequence[str]) -> bool:
        places, offset = self._places(words)
        starts = (at - offset for at in places[:_MOST_PLACES])
        return any(self._kept_words[start : start + len(words)] == words for start in starts if start >= 0)

    def _share_repeated(self, run: Run) -> float:
        """How much of a run the kept text says somewhere, counted in threes of words."""
        threes = _threes(run.words)
        return sum(three in self._kept_threes for three in threes) / len(threes) if threes else 0.0

    def _around(self, run: Run) -> Iterator[HtmlElement]:
        return (element for element in _with_ancestors(run.element) if element not in self.holds_kept)

    def _heading_standing(self, index: int, box: Sequence[HtmlElement]) -> Standing:
        """A heading is the article's when the text under it is. A lone letter heads a part of an index.

        A caption or an advertisement under it is passed over; a link is not, since the heading is its list's.
        """
        if len(self._runs[index].text) < 2:
            return Standing.NOT_ARTICLE
        if box and self._inside[box[-1]][-1] > index:
            return self._under.get(box[-1], Standing.NOT_ARTICLE)
        for later in range(index + 1, min(index + 1 + _FURTHEST_TEXT, len(self._runs))):
            if later in self._kept:
                return Standing.ARTICLE
            if later in self._unknown:
                return Standing.UNCLEAR
            standing = self._judged[later].standing
            if standing is not Standing.NOT_ARTICLE:
                return standing
            if self._runs[later].linked_away:
                return Standing.NOT_ARTICLE
        return Standing.NOT_ARTICLE

    def _is_a_note(self, run: Run) -> bool:
        """A footnote in a list of them: it opens with its number, linked back to the place it notes."""
        number = self._note_number(run.element)
        return number is not None and run.text.startswith(number)

    def _is_in_a_grid(self, box: Sequence[HtmlElement]) -> bool:
        """Inside a table that is not read row by row, and is not one framed cell: its words are fragments."""
        table = next((element for element in box if _tag(element) == "table"), None)
        return table is not None and self._grid(table)

    def _is_a_figures_own_text(self, box: Sequence[HtmlElement]) -> bool:
        """Text in a figure that shows something else, such as a description under a chart."""
        if any(_tag(element) == "blockquote" for element in box):
            return False
        figure = next((element for element in box if _tag(element) == "figure"), None)
        return figure is not None and self._shows_something(figure)

    def _is_certain(self, run: Run, box: Sequence[HtmlElement], kind: TextKind) -> bool:
        if kind is TextKind.FORMULA:
            return True  # a page may set one, and its number, in a table of one row
        if run.row is None and self._is_in_a_grid(box):
            return False
        if len(run.words) >= _REPEAT_WORDS and len(self._places(run.words)[0]) > _MOST_PLACES:
            return False  # the kept text says each part of it so often that not every place was looked at
        if kind in {TextKind.POST, TextKind.TABLE, TextKind.LIST}:
            return True
        if kind is TextKind.QUOTATION:
            return not self._is_a_figures_own_text(box) and self._share_repeated(run) < _PARTLY_REPEATED
        if kind is TextKind.BOX:
            return self._prose(box[-1])
        return _reads_as_sentence(run) and not _is_a_link(run)


def _reads_as_sentence(run: Run) -> bool:
    least = 5 if run.text.endswith(":") else 3
    return len(run.words) >= least and _SENTENCE_END.search(run.text) is not None


def _opens_like_a_button_or_a_pointer(run: Run) -> bool:
    return (
        run.row is None
        and not run.is_formula
        and (
            _POINTER.match(run.text) is not None
            or _LABEL.fullmatch(_without_signs_around(run.text)) is not None
        )
    )


def _is_a_link(run: Run) -> bool:
    return 10 * run.linked_away > 7 * len(run.text)


def _is_called(pattern: re.Pattern[str]) -> Callable[[HtmlElement], bool]:
    return lambda element: pattern.search(_class_and_id(element)) is not None


def _without_signs_around(text: str) -> str:
    start, stop = 0, len(text)
    while start < stop and not _is_in_a_word(text[start]):
        start += 1
    while start < stop and not _is_in_a_word(text[stop - 1]):
        stop -= 1
    return text[start:stop]


def _is_in_a_word(character: str) -> bool:
    return character.isalnum() or character == "_"


def _number_linked_back(element: HtmlElement) -> str | None:
    first = next((e for e in element.iter("a") if (e.get("href") or "").startswith("#")), None)
    number = "".join(str(piece) for piece in first.itertext()).strip() if first is not None else ""
    return number if number and _NOTE_NUMBER.fullmatch(number) is not None else None


def _is_a_grid(table: HtmlElement) -> bool:
    return any(sum(_tag(cell) in {"td", "th"} for cell in row) >= 2 for row in table.iter("tr"))


def _is_a_figure_of_something(figure: HtmlElement) -> bool:
    return any(_tag(inside) in {"figcaption", "img", "table"} for inside in figure.iter())


def _with_ancestors(element: HtmlElement) -> Iterator[HtmlElement]:
    yield element
    yield from element.iterancestors()


# --------------------------------------------------------------------------------------------
# A box the page holds twice
# --------------------------------------------------------------------------------------------


class _Copies:
    """Which runs say again what a copy of their box has said: a page holds one for phones, one for desks.

    Two elements are copies when their runs say the same, apart from what is not the article's. A row, an
    item or a line of verse is no box: an equal one stays, in the same table, list or quotation or another.
    """

    def __init__(self, reading: PageReading) -> None:
        self._runs = reading.runs
        counted = [
            index
            for index in range(len(reading.runs))
            if (judged := reading.judged.get(index)) is None
            or judged.standing is not Standing.NOT_ARTICLE
            or judged.repeated
        ]
        self._judged = reading.judged
        spans: dict[HtmlElement, tuple[int, int]] = {}
        for at, index in enumerate(counted):
            for element in _with_ancestors(reading.runs[index].element):
                spans[element] = (spans[element][0] if element in spans else at, at + 1)
        self._long: dict[HtmlElement, tuple[int, int]] = {}
        """The part of `_long_runs` in each element."""
        self._long_runs = [index for index in counted if len(reading.runs[index].words) >= _REPEAT_WORDS]
        long_before = [0]
        words_before = [0]
        for index in counted:
            words = len(reading.runs[index].words)
            long_before.append(long_before[-1] + (words >= _REPEAT_WORDS))
            words_before.append(words_before[-1] + words)
        for element, (start, stop) in spans.items():
            self._long[element] = (long_before[start], long_before[stop])
        tables = {
            next(above for above in run.row.iterancestors() if _tag(above) == "table")
            for run in reading.runs
            if run.row is not None
        }
        whole = {
            span
            for element, span in spans.items()
            if (
                _tag(element) in {"aside", "figure", "table"}
                or words_before[span[1]] - words_before[span[0]] >= _REPEAT_WORDS
            )
            and _tag(element) not in _HEADINGS
            and not any(
                above in tables or _tag(above) in {"ul", "ol", "dl", "blockquote"}
                for above in element.iterancestors()
            )
        }
        said = [tuple(reading.runs[index].words) or (reading.runs[index].text,) for index in counted]
        same: dict[tuple[tuple[str, ...], ...], list[int]] = {}
        for start, stop in whole:
            same.setdefault(tuple(said[start:stop]), []).append(start)
        self._places: dict[int, list[tuple[int, int]]] = {}
        """Of each run in a box with a copy: which box, and which of its runs."""
        for box, (runs, starts) in enumerate(same.items()):
            for start in starts if len(starts) > 1 else ():
                for step in range(len(runs)):
                    self._places.setdefault(counted[start + step], []).append((box, step))
        self._said_by: dict[tuple[int, int], int] = {}
        self._said_up_to: dict[HtmlElement, int] = {}
        """How far into an element's long runs each was said by a copy: it only grows."""
        for index in reading.kept:
            self.say(index)

    def say(self, index: int) -> None:
        """A run is in the text, or was named."""
        for place in self._places.get(index, ()):
            self._said_by.setdefault(place, index)

    def is_said(self, index: int) -> bool:
        if self._is_said_by_a_copy(index):
            return True
        judgement = self._judged[index]
        short = len(self._runs[index].words) < _REPEAT_WORDS
        if judgement.kind in {TextKind.TABLE, TextKind.LIST} or not (
            short or judgement.kind is TextKind.HEADING
        ):
            return False
        return self._its_box_is_said(index)

    def _its_box_is_said(self, index: int) -> bool:
        """A heading or a short line goes with the text beside it, in a copy with a line more or less."""
        for element in _with_ancestors(self._runs[index].element):
            start, stop = self._long.get(element, (0, 0))
            if stop - start > (index in self._long_runs[start : start + 1]):
                at = self._said_up_to.get(element, start)
                while at < stop and self._is_said_by_a_copy(self._long_runs[at]):
                    at += 1
                self._said_up_to[element] = at
                return all(long == index for long in self._long_runs[at : min(stop, at + 1)]) and (
                    self._rest_is_said(at + 1, stop)
                )
        return False

    def _rest_is_said(self, start: int, stop: int) -> bool:
        return all(map(self._is_said_by_a_copy, self._long_runs[start:stop]))

    def _is_said_by_a_copy(self, index: int) -> bool:
        """Or by the kept text, wherever it stands."""
        return (index in self._judged and self._judged[index].repeated) or any(
            self._said_by.get(place, index) != index for place in self._places.get(index, ())
        )


# --------------------------------------------------------------------------------------------
# The check
# --------------------------------------------------------------------------------------------


class PageTextPassageCheck:
    """The :class:`~debate_core.application.ports.passage_check.PassageChecker` for stored web pages.

    A PDF is not compared, and says so. Its raised numbers and stacked fractions are named all the same
    (:mod:`~debate_core.integrations.pdf_passage`).

    It also says when the page has its article in a PDF and the kept text may be only the abstract
    (:mod:`~debate_core.integrations.page_pdf`), which is about the page and not the passage.
    """

    def check(self, raw: bytes, *, content_type: str | None, text: str, start: int, end: int) -> PassageCheck:
        try:
            kind = document_kind_of(raw, content_type)
            if kind is DocumentKind.PDF:
                lacks = marks_a_card_lacks(raw, text=text, start=start, end=end)
                return PassageCheck(missing=lacks, uncheckable=Uncheckable.NOT_A_WEB_PAGE)
            if kind is not DocumentKind.HTML:
                return PassageCheck(uncheckable=Uncheckable.NOT_A_WEB_PAGE)
            tree = parse_page(decode_page(raw, content_type))
        except UnsupportedContentType:
            return PassageCheck(uncheckable=Uncheckable.NOT_A_WEB_PAGE)
        except ExtractionError:
            return PassageCheck(uncheckable=Uncheckable.PAGE_UNREADABLE)
        short = may_be_only_an_abstract(tree, text)
        return replace(self._compared(tree, text, start, end), may_be_only_an_abstract=short)

    def _compared(self, tree: HtmlElement, text: str, start: int, end: int) -> PassageCheck:
        reading = read_page(tree, text, mark_page(tree))
        before = len(words_of(text[:start]))
        passage = range(before, before + len(words_of(text[start:end])))
        if any(gap.start < passage.stop and passage.start < gap.stop for gap in reading.not_compared):
            return PassageCheck(uncheckable=Uncheckable.PAGE_DOES_NOT_MATCH)
        on_page = [at for at, at_kept in reading.matched.items() if at_kept in passage]
        if not on_page or len(on_page) < _LEAST_LINED_UP * len(passage):
            return PassageCheck(uncheckable=Uncheckable.PAGE_DOES_NOT_MATCH)
        signs = _missing_signs(reading, text, passage)
        seen = range(min(on_page), max(on_page) + 1)
        return PassageCheck(missing=tuple(_missing(reading, seen, signs, _BetweenMarks(reading, text))))


def _missing(
    reading: PageReading,
    passage: range,
    signs: Mapping[int, Sequence[MissingText]],
    between_marks: _BetweenMarks,
) -> Iterator[MissingText]:
    copies = _Copies(reading)
    for index, run in enumerate(reading.runs):
        if index in reading.kept:
            for words in _unmatched_stretches(reading, run, passage, between_marks.kept_in(run)):
                yield MissingText(TextKind.WORDS, len(words), words[:LONGEST_OPENING])
            yield from signs.get(index, ())
        elif run.is_formula:
            if index in signs and not copies.is_said(index):
                copies.say(index)
                yield from signs[index]
        elif (
            run.first_word in passage
            and index in reading.judged
            and reading.judged[index].standing is not Standing.NOT_ARTICLE
            and not copies.is_said(index)
        ):
            copies.say(index)
            yield MissingText(reading.judged[index].kind, len(run.text), run.text[:LONGEST_OPENING])


def _missing_signs(reading: PageReading, text: str, passage: range) -> dict[int, list[MissingText]]:
    """The formulas and raised numbers the passage lacks or changes, by the run each is in.

    A run the text lacks is named whole, so only one that is nothing but a formula has its marks looked for
    here.
    """
    search = MarkSearch(reading.matched, text, passage)
    missing: dict[int, list[MissingText]] = {}
    text_before = ""
    for index, run in enumerate(reading.runs):
        judged = reading.judged.get(index)
        if index in reading.kept or (
            run.is_formula and judged is not None and judged.standing is not Standing.NOT_ARTICLE
        ):
            found = search.missing(run.marks, first_word=run.first_word, text_before=text_before)
            if found:
                missing[index] = found
        text_before = f"{text_before} {run.text}"[-LONGEST_OPENING:]
    return missing


class _BetweenMarks:
    """Finds the few words between two notes' marks, which the kept text has and no alignment lines up.

    A word that a mark touches is not compared, so on a line with many marks what is left between two of them
    may be a word or two: too few to be matched by themselves in a long gap (`align_words`).
    """

    def __init__(self, reading: PageReading, text: str) -> None:
        self._reading = reading
        self._kept = words_of(text)
        self._lined_up = sorted(reading.matched)

    def kept_in(self, run: Run) -> set[int]:
        """Those of `run`'s unmatched words that stand in their place in the kept text."""
        words = _positions(run)
        marks = {words.start + one.words_before for one in run.marks if one.mark.kind is MarkKind.NOTE}
        found: set[int] = set()
        looked_to = 0
        for start, stop in pairwise(sorted({words.start, *marks, words.stop})) if marks else ():
            if any(at in self._reading.matched for at in range(start, stop)):
                continue
            at = self._place_of(self._reading.words[start:stop], self._gap_around(start), looked_to)
            if at is not None:
                found.update(range(start, stop))
                looked_to = at + stop - start
        return found

    def _gap_around(self, word: int) -> range:
        at = bisect.bisect_left(self._lined_up, word)
        before = self._reading.matched[self._lined_up[at - 1]] + 1 if at else 0
        is_last = at == len(self._lined_up)
        return range(before, len(self._kept) if is_last else self._reading.matched[self._lined_up[at]])

    def _place_of(self, words: list[str], gap: range, looked_to: int) -> int | None:
        starts = range(max(gap.start, looked_to), gap.stop - len(words) + 1)
        return next((at for at in starts if self._kept[at : at + len(words)] == words), None)


def _unmatched_stretches(
    reading: PageReading, run: Run, passage: range, between_marks: Set[int]
) -> Iterator[str]:
    stretch: list[str] = []
    for at in _positions(run):
        if at in passage and at not in reading.matched and at not in between_marks:
            stretch.append(reading.words[at])
        elif stretch:
            yield " ".join(stretch)
            stretch = []
    if stretch:
        yield " ".join(stretch)


# --------------------------------------------------------------------------------------------
# Putting text back
# --------------------------------------------------------------------------------------------


def put_back(tree: HtmlElement, paragraphs: Sequence[str], places: Places | None = None) -> tuple[str, ...]:
    """`paragraphs`, unchanged and in order, with the article's text they lack put back between them.

    A run goes in only when it is judged `ARTICLE`, the article's kept prose stands before and after it in
    the same part of the page (:func:`_is_among`), and the kept runs on each side are two different
    paragraphs: nothing is put inside a paragraph. Of a box the page holds twice one copy goes in
    (:class:`_Copies`), and nothing goes in beside a paragraph that says the same (:func:`_without_doubles`).
    """
    reading = read_page(tree, "\n\n".join(paragraphs), places=places)
    paragraph_of = [index for index, text in enumerate(paragraphs) for _ in words_of(text)]
    prose: dict[HtmlElement, list[int]] = {}
    for index in sorted(reading.kept):
        if _reads_as_prose(reading.runs[index]):
            for element in _with_ancestors(reading.runs[index].element):
                prose.setdefault(element, []).append(index)
    after: dict[int, list[Run]] = {}
    copies = _Copies(reading)
    on_page = sorted(reading.matched)
    for index, judgement in sorted(reading.judged.items()):
        if judgement.standing is not Standing.ARTICLE or not _is_among(
            prose, reading, index, boxed=judgement.boxed or judgement.kind is not TextKind.POST
        ):
            continue
        # The kept words on each side. `_is_among` found prose on both, so there are some.
        place = bisect.bisect_left(on_page, reading.runs[index].first_word)
        before, following = (paragraph_of[reading.matched[at]] for at in on_page[place - 1 : place + 1])
        if before < following and not copies.is_said(index):
            copies.say(index)
            after.setdefault(before, []).append(reading.runs[index])
    found_at: dict[int, list[int]] = {}
    for at, kept in reading.matched.items():
        found_at.setdefault(paragraph_of[kept], []).append(at)
    filled: list[str] = []
    for index, text in enumerate(paragraphs):
        filled.append(text)
        if index in after:
            put_in = _without_doubles(
                after[index], before=text, following=paragraphs[index + 1], holds_kept=reading.holds_kept
            )
            filled += [run.written for run in put_in]
            if put_in:
                kept = _kept_from_it(put_in[-1], paragraphs[index + 1 :], found_at, first=index + 1)
                filled[-1] = _without_its_kept_end(put_in[-1], kept)
    return tuple(filled)


def _kept_from_it(
    run: Run, following: Sequence[str], found_at: Mapping[int, Sequence[int]], *, first: int
) -> Iterator[str]:
    """The next paragraphs, as long as their words are found nowhere on the page but in `run`."""
    own = _positions(run)
    for index, paragraph in enumerate(following, start=first):
        if any(at not in own for at in found_at.get(index, ())):
            return
        yield paragraph


def _without_its_kept_end(run: Run, following: Iterable[str]) -> str:
    """What a run says before those last words of it that the library kept as the paragraphs after it.

    Of loose text in a `div`, "one<br>two<br>three", the library drops only what stands before the first
    line break. Its "two" and "three" are found nowhere else on the page.
    """
    kept: list[str] = []
    opens_with = ""
    its_end = 0
    for paragraph in following:
        if not kept:
            opens_with = next((paragraph[:start] for start, _ in word_places(paragraph)), "")
        kept += words_of(paragraph)
        if len(kept) >= len(run.words):
            break
        if run.words[-len(kept) :] == kept:
            its_end = len(kept)
    if not its_end:
        return run.written
    start = word_places(run.written)[-its_end][0]
    return run.written[:start].rstrip().removesuffix(opens_with).rstrip()


def _without_doubles(
    runs: Sequence[Run], *, before: str, following: str, holds_kept: Collection[HtmlElement]
) -> Sequence[Run]:
    """The runs that go in between two paragraphs, without one that would stand beside its double.

    A sidebar's heading may be the next section's too. It goes in when text of its own box goes in between
    the two; text of another box there leaves a heading over nothing, and then the same heading again. What
    holds kept text is no box of a run's own: a section's own heading has the whole article around it, and
    so has any box beside it.
    """
    left = len(runs) + 1
    while len(runs) < left:
        left = len(runs)
        runs = _apart_from(runs, before, holds_kept)
        runs = _apart_from(runs[::-1], following, holds_kept)[::-1]
    return runs


def _apart_from(runs: Sequence[Run], paragraph: str, holds_kept: Collection[HtmlElement]) -> Sequence[Run]:
    """`runs`, the nearest to `paragraph` first, without one that says the same and has nothing between."""
    between: set[HtmlElement] = set()
    apart: list[Run] = []
    for run in runs:
        if not _says_the_same(run.text, paragraph) or (
            (box := _own_box(run)) in between and box not in holds_kept
        ):
            apart.append(run)
            between.update(_with_ancestors(run.element))
    return apart


def _own_box(run: Run) -> HtmlElement:
    """What sets a run off, or else the nearest element around it that is no part of a box."""
    around = list(_with_ancestors(run.element))
    set_off = [element for element in around if _tag(element) in {"aside", "blockquote", "figure", "table"}]
    others = [e for e in around if (tag := _tag(e)) and _is_block(e, tag) and tag not in _PARTS_OF_A_BOX]
    return (set_off or others or around)[0]


def _says_the_same(text: str, other: str) -> bool:
    return (words_of(text) or text.split()) == (words_of(other) or other.split())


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
