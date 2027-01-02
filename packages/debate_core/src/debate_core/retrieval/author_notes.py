"""What a page says about one of its authors, cut by rules (v1-e09-t42).

A credential is only as good as the text it is read from. "Chief economist" two lines under a byline is
usually someone the article quotes. So the text a credential may rest on is cut here, by code, one author at
a time, and each :class:`AuthorNote` says whom it is about:

* the page's **JSON-LD** entry for the author, matched by name wherever it is nested: job title, employer,
  affiliation and description;
* **a sentence whose subject is the author** ("Mara Quell is ...", "Quell covers ..."), and the sentences
  after it that go on about them ("She previously ...");
* **the byline and what is set beside it**: "By Mara Quell / Staff reporter", "By Ambassador Mara Quell",
  "Mara Quell, professor of ...", and a role on the line under the name;
* **a labelled affiliation** beside the name, as papers print it ("Affiliation: Harbor Institute"), up to the
  next author's name;
* a sole author's own words at the end of the text: "I am a student at ...";
* on a web page (`v1-e09-t103`), **the lines under the name**, a post right after the name, and the note
  with the byline's star (:mod:`~debate_core.retrieval.lines_by_a_name`); the institution in the page's
  **author tags**, when the page shows no other; and on the author's own page, the bio under the heading
  with their name, in the first person or with the name left out. Where the cite has initials, all of it is
  read for the one full name that fits them (:mod:`~debate_core.retrieval.full_first_names`).

A passage ends where it turns to somebody else (:func:`_turns_to_another`): "Mara Quell reports that Dana
Pike, chief economist at ..." gives her no title, and neither does "She is chief economist ..." after "Mara
Quell wrote to Dana Pike".

Five things that stand where a role does are none (`v1-e09-t101`, and the last since `v1-e09-t103`):

* a **label of the page** under the name (:func:`_is_a_label`): "More from this expert", or the heading of the
  next section;
* the post of **a person the article mentions or quotes**: "a term coined / by Dana Pike, the first fellow of
  ..." breaks a sentence, and opens as a byline does (:mod:`~debate_core.retrieval.carried_on_lines`); and
  what a speaker says after their name and a colon (:func:`_is_what_they_say`) is about somebody else;
* an institution the author only **thanks for its support**
  (:func:`~debate_core.retrieval.bio_sentences.without_thanks`);
* a present job in the hidden data that the bio on the page calls former: :func:`shown_about` is what the page
  shows, and :mod:`~debate_core.retrieval.credential_dates` compares the two;
* a role's word **in the title of a work** (:mod:`~debate_core.retrieval.work_titles`): "Mara Quell wrote The
  Silt Director". A passage that says no more is no note, and the check refuses the word from any other.

A surname that two of the work's authors share names neither when it stands alone.

No page may stall this code, because `cut` waits for it and no timeout can stop it: no pattern tries one text
in many ways, and the mentions, names and notes read are capped.

A sentence that only mentions the author gives no note, and neither does one about somebody who shares the
surname: a surname alone counts only where no other first name stands before it.

:func:`read_page` reads what these need from a page's bytes, and :func:`author_link` and
:func:`full_text_link` find the two pages a cite may read beyond the article: the author's page, when the
article links the author's own name to it on its own site, and a paper's full text, from its abstract page.

:func:`unstated_words` is the check on a credential: the words of it a text does not state.
"""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import islice
from typing import Any, Final, cast
from urllib.parse import parse_qsl, urljoin, urlsplit

from debate_core.retrieval.arxiv_abstract import arxiv_link
from debate_core.retrieval.author_names import is_one_full_name
from debate_core.retrieval.bio_sentences import sentences, without_thanks
from debate_core.retrieval.canonical_url import InvalidUrlError, canonicalize_url
from debate_core.retrieval.carried_on_lines import SAYS, VERB, goes_on_with_by
from debate_core.retrieval.citation_harvest import page_facts
from debate_core.retrieval.full_first_names import full_names_for
from debate_core.retrieval.json_ld import json_ld_nodes, json_ld_people, json_ld_types
from debate_core.retrieval.lines_by_a_name import (
    after_the_name,
    is_a_name_line,
    lines_under,
    opens_with_another,
    posts_stand_above,
    starred,
)
from debate_core.retrieval.page_title import folded, the_title_line
from debate_core.retrieval.person_names import (
    CREDENTIAL,
    ROLE,
    TITLES,
    name_words,
    names_an_institution,
    same_person,
)
from debate_core.retrieval.printed_credentials import only_their_own
from debate_core.retrieval.work_titles import titles_with_a_role, without_titles
from debate_core.retrieval.writers_page import on_the_same_site

__all__ = [
    "MAX_NOTE_CHARS",
    "AuthorNote",
    "HiddenJob",
    "SourcePage",
    "author_link",
    "author_notes",
    "bylined_names",
    "full_text_link",
    "has_an_author_heading",
    "is_a_bio",
    "names_in_full",
    "read_page",
    "says_author_at",
    "sentences",
    "shown_about",
    "states_role",
    "under_the_title",
    "unstated_words",
]

MAX_NOTE_CHARS: Final = 700
"""The longest note: a bio's first sentences, which hold the role and the institution."""
_MASTHEAD_BLOCKS: Final = 14
_MASTHEAD_CHARS: Final = 450
_ABOUT_BLOCKS: Final = 8
_MENTIONS_READ: Final = 40
"""How many mentions of one name are read in one paragraph."""
_OTHERS_READ: Final = 100
"""How many of a work's other authors are looked for; a physics paper may have three thousand."""
_NOTES_KEPT: Final = 50
_READ_AHEAD: Final = 2 * MAX_NOTE_CHARS
"""How far from a name its sentences are read: past the longest note, so a cut note is the same."""
_LONGEST_SUBJECT: Final = 400

_ROLE_WORD: Final = re.compile(rf"\b{ROLE}\b", re.IGNORECASE)
_AUTHOR_AT: Final = re.compile(r"\bauthors?\s+at\b", re.IGNORECASE)
_AN_AUTHOR: Final = re.compile(r"\bauthors?\b", re.IGNORECASE)
_WORK: Final = re.compile(
    r"\b(?:covers|teaches|writes (?:about|for|on)|reports (?:on|for)|works (?:at|for|as)|leads|directs|edits|"
    r"researches|studies|specializes)\b"
)
_ROLE_LINE: Final = re.compile(
    rf"(?:[\w&’'.-]+ ){{0,5}}?{ROLE}(?:\s+emerit(?:us|a))?"
    r"(?=$|\s*[,/|(–—-]|\s+(?:at|of|for|and|with|in|on|to)\b)",
    re.IGNORECASE,
)
"""A line that opens with a role, as set under a name: "Senior Fellow, Harbor Program". Not a headline that
opens with an office and its holder ("President Reed signs ...")."""
_JOINT_VERB: Final = r"(?:are|were|teach|work|serve|write|lead|direct|cover|report|study)\b"
_DEGREES: Final = r"(?:,?\s*(?:\([^)]{1,60}\)|(?>(?:[A-Z][A-Za-z]{0,3}\.?){1,4})(?=[\s,(])))*+,?"
"""What may stand between a name and its verb: ", Ph.D.," or ", MT (ASCP),". Atomic and possessive: a word in
capitals splits into such pieces in many ways, and trying them all never ends on a line of them."""
_DOES: Final = rf"{_DEGREES}\s+(?:also\s+|now\s+)?{VERB}"
_GOES_ON: Final = re.compile(
    r"(?:He|She|They|His|Her|Their|Previously|Formerly|Additionally|Prior to|Before joining|Before that)\b"
)
_LABEL: Final = re.compile(
    r"(?P<label>Affiliations?|Institutions?|Division|Department|E-?mails?|Role|ORCID|Address)\s*:\s*"
)
_BY_START: Final = re.compile(
    r"^\W*(?:(?:words|story|written|report|reporting|text|analysis|opinion)\s+)?by\b[\s:—–-]*", re.IGNORECASE
)
_NAME: Final = (
    r"[A-ZÀ-ÖØ-Þ][\w.’'-]*(?:\s+(?:de|da|di|del|der|den|van|von|bin|ibn|al|el|la|le|dos|du))*"
    r"(?:\s+[A-ZÀ-ÖØ-Þ][\w.’'-]*){1,3}"
)
_BYLINE: Final = re.compile(
    r"^\W*(?:(?i:words|story|written|reporting)\s+)?(?:[Bb]y|BY)\s*[:—–-]?\s*"
    rf"(?P<names>{_NAME}(?:\s*(?:,\s*and|,|and|&)\s*{_NAME})*)"
)
_SUBJECT: Final = re.compile(rf"^(?:(?:The|Dr|Hon|Prof|Mr|Ms|Mrs)\.?\s+)*(?P<name>{_NAME}?){_DOES}")
_SPEAKING: Final = (
    r"(?:(?:writes?|wrote|written|reports?|reported|speaks?|spoke|spoken|talks?|talked|married|introduced) "
    r"to|(?:writes?|wrote|written|speaks?|spoke|spoken|talks?|talked|meets?|met|lives?) (?:with|alongside)|"
    r"(?:interviewed|quoted|hired|joined|edited|succeeded|accompanied|mentored|advised|supervised|asked|"
    r"told|taught) by|(?:studies|studied|serves|served|works|worked|trained) under|"
    r"tells?|told|asks?|asked|interview(?:s|ed|ing)?|meets?|met|quotes?|quoted|profile[sd]|thank(?:s|ed)|"
    r"(?:grateful|thankful|indebted) to|hire[sd]?|"
    r"succeed(?:s|ed)|replace[sd])"
)
_WHERE: Final = re.compile(r",\s+where\b")
_MEETS: Final = re.compile(rf"\b{_SPEAKING}\b")
_THAT: Final = re.compile(
    r"\b(?:reports?|reported|writes?|wrote|written|says?|said|argue[sd]?|finds?|found|shows?|showed|shown|"
    r"believe[sd]?|warn(?:s|ed)?|note[sd]?|claim(?:s|ed)?|announce[sd]?|explain(?:s|ed)?|learn(?:s|ed)?)"
    r"(?P<that>\s+that)\b"
)
_SPOKEN_TO: Final = re.compile(
    rf"\b{_SPEAKING}\s+(?:(?:the|an?|its|then|former)\s+)*(?:{ROLE}\s+)*(?:(?:Dr|Mr|Ms|Mrs|Prof)\.\s+)?"
    rf"(?P<name>{_NAME}|[A-ZÀ-ÖØ-Þ][\w’'-]+)"
)
_NAMED: Final = re.compile(rf"(?P<before>work(?:s|ed|ing)? with|[\w’'-]+|,)\s+(?P<name>{_NAME})")
_WITH_A_ROLE: Final = re.compile(
    rf"{_NAMED.pattern},\s+(?!(?:and|or|where|as)\b)(?:[\w&’'.-]+\s+){{0,5}}?(?i:{ROLE})\b"
)
_IN_A_WORK_ABOUT: Final = re.compile(
    r"\b(?:profile|biography|portrait|obituary|interview|conversation|story|article|essay|book|film)s?\s+"
    rf"(?:of|on|about|with)\s+(?P<name>{_NAME}),\s+(?!(?:and|or|where|as)\b)"
    rf"(?:[\w&’'.-]+\s+){{0,5}}?(?i:{ROLE})\b"
)
"""Somebody the author wrote about, and their role: "a profile of Dana Pike, chief economist at ..."."""
_A_FORMER_ONE: Final = re.compile(
    rf"\b(?:{_SPEAKING}|about|with)\s+(?:(?:an?|the|its|his|her|their|two|several)\s+)?"
    rf"(?=former\s+(?:[\w&’'.-]+\s+){{0,3}}?{ROLE}\b)"
)
"""Somebody the author met or wrote about, by what they were: "interviewed a former editor at ..."."""
_ROLE_THEN_NAME: Final = re.compile(rf"\b(?:{ROLE}\s+)+(?P<name>{_NAME})")
_NOT_A_PERSON_AFTER: Final = re.compile(
    r"at|of|for|in|from|on|the|an?|to|with|by|its|his|her|their|via|and|,|near|than|since|as|includ(?:es|ing)|"
    r"is|was|are|has|holds|held|received|earned|won|covers|covered|teaches|taught|leads|led|directs|directed|"
    r"(?:co-)?founded|edits|edited|joined|runs|ran|chairs|publishes"
)
"""What stands before the name of an institution, a place or a beat, and not before a person's: "at Harbor
News, editor of ...", against "that Dana Pike, chief economist at ..."."""
_POINTS_AT_THE_PAGE: Final = re.compile(
    r"^\W*(?:about|more|follow|meet|ask)\b(?!-)|^\W*contact(?:\s*:|\s+(?:the|an?|his|her|their)\b)|"
    rf"^\W*contact\s+(?={ROLE}\W*$)|\b(?:this|these|that|those|our|your|my)\b",
    re.IGNORECASE,
)
"""Words that speak of somebody from outside, before a role: "More from this expert", "Meet the editor". A
job may begin with "contact" ("Contact tracing researcher"), so that one counts only before "the" and the
like, or before a bare role."""
_MANY: Final = re.compile(rf"(?:[\w&’'.-]+ ){{0,3}}?{ROLE}(?<=s)", re.IGNORECASE)
"""A line that names more people than one, and nothing else: "Contributors", "Related experts"."""
_SPOKEN: Final = re.compile(r"\b(?:I|[Ww]e|[Yy]ou|me|us|[Yy]our|our|my|[Ll]et['’]s)\b|[?!]\W*$")
"""Words of somebody talking, to somebody. "US" and "Our World" are names."""
_WHO: Final = re.compile(r",?\s+(?:who|whose)\b")
_ONCE: Final = re.compile(
    r"\W*(?:(?:an?|the)\s+)?(?:former(?:ly)?|previously|once|retired|until)\b[^.;:!?]*,\s*$", re.IGNORECASE
)
"""What a bio may set before the name: "A former editor at Harbor News, Mara Quell is ..."."""
_ONLY_THEY: Final = re.compile(r"(?:They|Their)\b")
_SIGNED: Final = re.compile(
    rf"(?:^|\band\s+|;\s*)(?P<name>{_NAME}),\s+(?:[\w&’'.-]+\s+){{0,3}}?(?i:{ROLE})\b"
)
_SIGNATURE_CHARS: Final = 400
_ABOUT_HEADING: Final = re.compile(
    r"^\W*(?:about the authors?(?:\(s\))?|author (?:information|bio(?:graphy)?)|biographical sketch)\b",
    re.IGNORECASE,
)
_HEADING_OF: Final = re.compile(rf"^ of (?P<name>{_NAME})")
_MONTH_AFTER: Final = re.compile(
    r"\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)$",
    re.IGNORECASE,
)
_FIRST_PERSON: Final = re.compile(r"I(?:['’]m| am) (?:an?|the|currently)\b")
_THEIR_OWN: Final = re.compile(r"I(?:['’]m| am| work| teach)\b")
_NAMELESS: Final = re.compile(rf"(?:is|was) (?:(?:currently|now) )?(?:an?|the) .*?\b(?i:{ROLE})\b")
"""A bio that its page heads with the name, and that goes on without it."""
_LINES_TO_A_BIO: Final = 3
_A_PIECE: Final = re.compile(r"\W*(?:the|an?|of|and|for|at|in)?\W*", re.IGNORECASE)
_IN_A_CREDIT: Final = re.compile(
    r"^(?:This|The) (?:website|site|page|article|paper|report|essay|entry|guide) (?:is|was) "
    r"(?:co-)?(?:created|written|authored|founded|prepared|produced) by\s+$"
)
"""What a page says of who made it, up to the name."""
_A_LOOSE_END: Final = re.compile(r"[\s,;&]*(?:\band)?[\s,;&]*$")
_A_BUTTON: Final = re.compile(r"(?<=[a-z])Follow$")
"""A link's text that runs on from an institution's name."""
_ELLIPSIS: Final = re.compile(r"(?:…|\.\.\.)[\s\])]*$")
_MORE: Final = r"(?:read|see|show|view|learn)\s+(?:more|(?:the\s+)?full\s+bio(?:graphy)?)"
_ABOUT_WHOM: Final = r"(?:\s+about\s+(?:the\s+author|\w+(?:\s+[\w.'’-]+){0,3}))?\W*"
_READ_MORE: Final = re.compile(rf"\W*(?:{_MORE}|full\s+bio(?:graphy)?|more){_ABOUT_WHOM}", re.IGNORECASE)
"""A page's own words for "the rest is elsewhere", and nothing else."""
_ENDS_IN_READ_MORE: Final = re.compile(rf"\s{_MORE}{_ABOUT_WHOM}$", re.IGNORECASE)
"""The same words as the last of a bio's own paragraph."""
_NOTE_END: Final = 60
_JOINED: Final = re.compile(r"\s*(?:,\s*and|,|and|&)\s+(?:Dr\.?\s+)?|\s*&\s*")


@dataclass(frozen=True, slots=True)
class AuthorNote:
    """One passage of a page about one author."""

    about: str
    """The author, as the caller named them."""
    text: str
    states_role: bool
    """Whether it holds a role or the work they do: more than a name, a place or an institution."""
    is_cut_off: bool = False
    """Whether the page itself stops it short, at an ellipsis or its own "Read more" (v1-e09-t52)."""
    is_hidden: bool = False
    """Whether it comes from the page's JSON-LD, which its reader never sees (v1-e09-t52)."""


@dataclass(frozen=True, slots=True)
class HiddenJob:
    """What a page's JSON-LD gives as a person's job, which no reader sees."""

    name: str
    title: str
    employers: tuple[str, ...]
    description: str

    @property
    def said(self) -> str:
        return "; ".join(dict.fromkeys(filter(None, (self.title, *self.employers, self.description))))


@dataclass(frozen=True, slots=True)
class SourcePage:
    """What a page's bytes hold that the notes and links are read from."""

    blocks: tuple[str, ...]
    """Its visible text, one entry for each line or paragraph a browser sets apart."""
    people: tuple[tuple[str, str], ...] = ()
    """Each JSON-LD person's name, and what the entry says of them."""
    links: tuple[tuple[str, str], ...] = ()
    """Each link's text and absolute address, then each JSON-LD person's name and `url`."""
    full_text: str | None = None
    """The page's own `citation_fulltext_html_url`, when it states one."""
    own_lines: frozenset[str] | None = None
    """The blocks of the article's own column; None when the page does not tell them apart."""
    headings: tuple[tuple[str, int], ...] = ()
    """The text and rank of the blocks that are headings, 1 the highest."""
    jobs: tuple[HiddenJob, ...] = ()
    """The entries of :attr:`people`, each with the job apart from the description."""
    canonical: str | None = None
    """The address the page gives as its own."""
    tagged: tuple[tuple[str, str], ...] = ()
    """Each author the page's `citation_author` tags name, with an institution the tags give them."""
    is_web: bool = False
    """Whether the blocks are a web page's lines. A PDF's are its paragraphs, and what it prints by a name is
    read by where it stands (:mod:`~debate_core.retrieval.printed_credentials`)."""


# --------------------------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------------------------


def _plain(text: str) -> str:
    """`text` with accents dropped and apostrophes alike, one character for each of its own."""
    if text.isascii():
        return text
    return "".join(
        "'" if c == "’" else unicodedata.normalize("NFKD", c)[:1] if ord(c) > 127 else c for c in text
    )


def _full_name(name: str) -> str | None:
    """A pattern for the name written in full, either way round; None for a name of one word."""
    words = [_plain(word) for word in name_words(name)]
    if len(words) < 2:
        return None
    first, last = re.escape(words[0]), re.escape(words[-1])
    dot = r"\.?" if len(words[0]) == 1 else ""
    return rf"(?<!\w)(?:{first}{dot}(?:\s+[\w.'-]+){{0,3}}?\s+{last}|{last},\s*{first}{dot})(?![^\W\d_])"


def names_in_full(name: str, text: str) -> bool:
    """Whether `text` gives `name` in full, first name and surname."""
    pattern = _full_name(name)
    return pattern is not None and re.search(pattern, _plain(text), re.IGNORECASE) is not None


def _mentions(
    block: str, name: str, *, first_name_alone: bool = False, surname_alone: bool = True
) -> list[tuple[int, int]]:
    """Where `block` names the author: in full, or by a surname no other first name stands before."""
    words, text = [_plain(word) for word in name_words(name)], _plain(block)
    if not words or words[-1].casefold() not in text.casefold() and not first_name_alone:
        return []
    full = _full_name(name)
    found = re.finditer(full, text, re.IGNORECASE) if full is not None else ()
    spans = [match.span() for match in islice(found, _MENTIONS_READ)]
    for single in [*words[-1:] * surname_alone, *words[:1] * first_name_alone]:
        if len(single) < 2:
            continue
        alone = re.finditer(rf"(?<![\w-]){re.escape(single)}(?!\w)", text)
        for match in islice(alone, 2 * _MENTIONS_READ):
            if any(start <= match.start() < end for start, end in spans):
                continue
            before = text[max(0, match.start() - 80) : match.start()].split()
            previous = before[-1].strip("“\"'(") if before else ""
            is_name = re.fullmatch(r"[A-Z][a-zA-Z'-]*\.?", previous) is not None
            if not is_name or folded(previous).strip(".") in TITLES:
                spans.append(match.span())
    return sorted(spans)[:_MENTIONS_READ]


# --------------------------------------------------------------------------------------------
# Notes
# --------------------------------------------------------------------------------------------


def author_notes(
    page: SourcePage,
    name: str,
    others: Iterable[str] = (),
    *,
    closing: Sequence[str] = (),
    their_own_page: bool = False,
) -> tuple[AuthorNote, ...]:
    """What `page` says about `name`, best first and each passage once; see the module docstring.

    `others` are the work's other authors, whose names end a passage. `closing` holds the source's last
    paragraphs, where a sole author may write "I am ...". On `their_own_page` a first name alone is theirs.
    """
    others = tuple(others)
    named = (*(person for person, _ in page.people), *others)
    if page.is_web and (fitting := full_names_for(name, page.blocks, named)):
        if len(fitting) != 1:
            return ()
        found = author_notes(page, fitting[0], others, closing=closing, their_own_page=their_own_page)
        return tuple(replace(note, about=name) for note in found)
    rest = _others(name, others)
    alone = their_own_page or not _share_a_surname(name, rest)
    ranks = _ranks(page.headings)
    entries = [f"{stated}: {said}" for stated, said in page.people if said and same_person(stated, name)]
    own = _their_own_words(page, name, rest) if their_own_page else []
    subject: list[str] = [*own]
    beside: list[str] = []
    their_bio = their_own_page
    for index, block in enumerate(page.blocks):
        spans = _mentions(block, name, first_name_alone=their_bio, surname_alone=alone)
        their_bio = their_own_page
        named = [found for other in rest for found in _mentions(block, other)] if spans else []
        for span in spans:
            if said := _sentences_about(page.blocks, index, span, name, named):
                subject.append(said)
                their_bio = True
            elif said := _set_beside(page.blocks, index, span, rest, named, ranks, is_web=page.is_web):
                beside.append(said)
    if own:
        told = " ".join((name, *own))
        beside = [
            said for said in beside if unstated_words(said, told) and not any(one in said for one in own)
        ]
    if not rest:
        subject += [text for text in closing if _FIRST_PERSON.match(text)]
    if not any(map(names_an_institution, (*entries, *subject, *beside))):
        tagged = [f"{stated}: {one}" for stated, one in page.tagged if same_person(stated, name)]
        entries = entries or tagged
    ordered = (*entries, *sorted(subject, key=lambda said: not states_role(said)), *beside)
    texts = list(dict.fromkeys(map(_as_a_note, ordered)))
    texts = [text for text in texts if text and not _names_only_a_work(text)][:_NOTES_KEPT]
    hidden = set(map(_as_a_note, entries))
    return tuple(
        AuthorNote(name, text, states_role(text), _is_cut_off(page.blocks, text), text in hidden)
        for text in texts
        if not any(text != other and text in other for other in texts)
    )


def _their_own_words(page: SourcePage, name: str, others: Sequence[str]) -> list[str]:
    """What an author's own page says of them without naming them, under the heading with their name: the bio
    next to it, in the first person, or the one paragraph that leaves the name out ("is a professor at ...").
    Further down, after another heading or another name, "I" may be a reader."""
    head = next((text for text, rank in page.headings if rank == 1 and is_a_name_line(text, (name,))), None)
    at = next((at for at, block in enumerate(page.blocks) if block == head), None)
    if at is None or not same_person(page.blocks[at], name):
        return []
    headings = {text for text, _ in page.headings}
    kept: list[str] = []
    for block in page.blocks[at + 1 : at + 1 + _LINES_TO_A_BIO]:
        if block in headings or is_a_name_line(block, others):
            break
        if _THEIR_OWN.match(block) is not None:
            kept.append(block)
            break
    nameless = [block for block in page.blocks[at + 1 :] if _NAMELESS.match(block) is not None]
    bios = [*kept, *(nameless if len(nameless) == 1 else ())]
    return [said for bio in bios if (said := _up_to_another(bio, name))]


def _up_to_another(bio: str, name: str) -> str:
    """The sentences of a `bio` that go on about its subject, up to somebody else; "" without a credential."""
    first, *after = sentences(bio[:_READ_AHEAD])
    kept: list[str] = []
    for sentence in (first, *after):
        if kept and re.match(r"(?:I|My)\b", sentence) is None and _GOES_ON.match(sentence) is None:
            break
        turns = _turns_to_another(sentence, name)
        kept.append(sentence if turns is None else _A_LOOSE_END.sub("", sentence[:turns]))
        if turns is not None:
            break
    return " ".join(kept) if CREDENTIAL.search(kept[0]) is not None else ""


def _others(name: str, others: Iterable[str]) -> list[str]:
    """The people of `others` who are not `name`."""
    return [
        other
        for other in others
        if not same_person(other, name) and not folded(other).startswith(folded(name).strip())
    ][:_OTHERS_READ]


def _share_a_surname(name: str, others: Iterable[str]) -> bool:
    mine = [folded(word) for word in name_words(name)[-1:]]
    return any([folded(word) for word in name_words(other)[-1:]] == mine for other in others)


def _names_only_a_work(text: str) -> bool:
    """Whether the title of a work holds the only role or institution in `text`, which does not even call the
    person its author."""
    return (
        bool(titles_with_a_role(text))
        and CREDENTIAL.search(rest := without_titles(text)) is None
        and _WORK.search(rest) is None
        and _AN_AUTHOR.search(rest) is None
    )


def _as_a_note(text: str) -> str:
    return _cut(without_thanks(_without_author_at(" ".join(text.split()))))


def shown_about(page: SourcePage, name: str, others: Iterable[str] = ()) -> str:
    """What `page` shows its reader about `name`, a sentence a line, for telling when they held a role: each
    sentence that opens with the name, or with what they once were, and the ones that go on about them. Never
    a role to write: a note is."""
    rest = _others(name, others)
    alone = not _share_a_surname(name, rest)
    kept: list[str] = []
    for index, block in enumerate(page.blocks):
        for span in _mentions(block, name, surname_alone=alone):
            start = max(0, span[0] - _READ_AHEAD)
            opening = sentences(f"{block[start : span[0]]}X")[-1].removesuffix("X")
            if opening.strip() and not _ONCE.match(opening) and not _is_a_title(opening.strip()):
                continue
            sentence = opening + sentences(block[span[0] : span[0] + _READ_AHEAD])[0]
            kept.append(sentence[: _turns_to_another(sentence, name)])
            if goes_on := _sentences_about(page.blocks, index, span, name, ()):
                kept.append(goes_on)
        if len(kept) >= _NOTES_KEPT:
            break
    return "\n".join(dict.fromkeys(kept))


def _is_cut_off(blocks: Sequence[str], note: str) -> bool:
    """Whether the page shows only the start of the passage `note`: it ends in an ellipsis or the page's own
    "Read more", or that stands after it. A note this module cut itself has more of the bio after it."""
    if any(ending.search(note) is not None for ending in (_ELLIPSIS, _ENDS_IN_READ_MORE)):
        return True
    end = note[-_NOTE_END:]
    for index, block in enumerate(blocks):
        text = " ".join(block.split())
        if (at := text.rfind(end)) < 0:
            continue
        after = text[at + len(end) :].strip() or next(iter(blocks[index + 1 : index + 2]), "")
        if _READ_MORE.fullmatch(after.strip()) is not None:
            return True
    return False


def says_author_at(text: str) -> bool:
    """Whether `text` holds a site's own boilerplate for whoever has an account there: "Author at Harbor
    News". It is never a credential (the PM's ruling of 2026-12-26)."""
    return _AUTHOR_AT.search(text) is not None


def _without_author_at(note: str) -> str:
    """`note` without a sentence that says "author at" a site and no role besides."""
    if not says_author_at(note):
        return note
    return " ".join(said for said in sentences(note) if not says_author_at(said) or states_role(said))


def states_role(text: str) -> bool:
    """Whether `text` holds a role outside the title of a work, or the work somebody does."""
    if _WORK.search(text) is not None:
        return True
    return _ROLE_WORD.search(text) is not None and _ROLE_WORD.search(without_titles(text)) is not None


def _sentences_about(
    blocks: Sequence[str], index: int, span: tuple[int, int], name: str, named: Sequence[tuple[int, int]]
) -> str | None:
    """The sentence that has the author named at `span` as its subject, and those that go on about them.
    `named` holds where the block names the work's other authors."""
    block, start = blocks[index], span[0]
    joint = _joint_subject(block, span, named)
    if joint is not None:
        start = joint
    elif re.match(_DOES, block[span[1] : span[1] + _READ_AHEAD]) is None:
        return None
    first, *after = sentences(block[start : start + _READ_AHEAD])
    if (turns := _turns_to_another(first, name)) is not None:
        first = first[:turns].rstrip(" ,;:—–-")
        return first if CREDENTIAL.search(first) or states_role(first) else None
    kept = [first]
    for sentence in (*after, *blocks[index + 1 : index + 3]):
        if sum(map(len, kept)) + len(sentence) > MAX_NOTE_CHARS:
            break
        two = joint is not None and len(kept) == 1
        pronoun = _ONLY_THEY if two or _names_only_another(kept, name) else _GOES_ON
        goes_on = pronoun.match(sentence) is not None or any(
            at <= 5 and re.match(_DOES, sentence[end:])
            for at, end in _mentions(sentence, name, first_name_alone=True)
        )
        if not goes_on:
            break
        if (turns := _turns_to_another(sentence, name)) is not None:
            kept.append(sentence[:turns].rstrip(" ,;:—–-"))
            break
        kept.append(sentence)
    return " ".join(kept)


def _turns_to_another(sentence: str, name: str) -> int | None:
    """Where a sentence about `name` turns to somebody else, so that a role after it, or a "She" in the next
    sentence, may be theirs: "reports **that** ...", "wrote to **Dana Pike**", "**Dana Pike**, chief economist
    at ...". None when it does not. An institution's name is not a person's."""
    places = [match.start("that") for match in _THAT.finditer(sentence)]
    places += [match.end() for match in _A_FORMER_ONE.finditer(sentence)]
    for pattern in (_SPOKEN_TO, _WITH_A_ROLE, _IN_A_WORK_ABOUT, _ROLE_THEN_NAME):
        places += [match.start() for match in pattern.finditer(sentence) if _is_another(match, name)]
    return min(places, default=None)


def _names_only_another(sentences: Sequence[str], name: str) -> bool:
    """Whether the last of `sentences` names somebody besides `name`, and none of them gives `name` a role,
    so that "She" after them may be either of the two."""
    return not any(map(states_role, sentences)) and any(
        _is_another(match, name) for match in _NAMED.finditer(sentences[-1])
    )


def _is_another(match: re.Match[str], name: str) -> bool:
    """Whether the name in `match` is a person's, and not `name`'s. "Harbor News, where ..." is a place."""
    before = match.groupdict().get("before", "").casefold()
    if _WHERE.match(match.string, match.end("name")) is not None:
        return False
    return (
        _NOT_A_PERSON_AFTER.fullmatch(before) is None
        and CREDENTIAL.search(match["name"]) is None
        and not same_person(match["name"], name)
    )


def _joint_subject(block: str, span: tuple[int, int], named: Sequence[tuple[int, int]]) -> int | None:
    """Where a subject naming this author and others begins ("Mara Quell and Tobin Asher are ...")."""
    spans = sorted({span, *named})
    first = last = spans.index(span)
    while first > 0 and _JOINED.fullmatch(block[spans[first - 1][1] : spans[first][0]]):
        first -= 1
    while last + 1 < len(spans) and _JOINED.fullmatch(block[spans[last][1] : spans[last + 1][0]]):
        last += 1
    if first == last or re.match(rf"\s+{_JOINT_VERB}", block[spans[last][1] :]) is None:
        return None
    return spans[first][0]


def _set_beside(
    blocks: Sequence[str],
    index: int,
    span: tuple[int, int],
    others: Sequence[str],
    named: Sequence[tuple[int, int]],
    ranks: Mapping[str, int],
    *,
    is_web: bool = False,
) -> str | None:
    """What a byline, a list of authors or a heading sets beside the author's name."""
    block = _A_BUTTON.sub("", blocks[index]) if is_web else blocks[index]
    if goes_on_with_by(blocks[index - 1] if index else None, block):
        return None
    end = min((start for start, _ in named if start >= span[1]), default=len(block))
    before, written, after = block[: span[0]], block[span[0] : span[1]], block[span[1] : end]
    if labelled := _labelled(blocks, index, after, stopped=end < len(block), others=others):
        return f"{written}. {labelled}"
    by = _BY_START.match(before) is not None
    lead = _BY_START.sub("", before).strip(" \t—–-")
    a_number_before = is_web and lead != "" and not any(map(str.isalpha, lead))
    if (
        a_number_before
        or any(stop <= span[0] for _, stop in named)
        or (is_web and _IN_A_CREDIT.match(before) is not None)
    ):
        lead = ""
    titled = 0 < len(lead) <= 60 and _is_a_title(lead)
    if lead and not titled:
        return None
    stated = re.match(r"\s*(?P<mark>[,/|(–—:-])\s*(?P<beside>\S.*)", after)
    beside = sentences(stated["beside"][:_READ_AHEAD])[0] if stated is not None else ""
    if stated is not None and stated["mark"] == ":" and _is_what_they_say(blocks, written, beside):
        return None
    beside = beside[: _turns_to_another(beside, written)]
    beside = _A_LOOSE_END.sub("", beside)
    if a_number_before or (is_web and _is_no_credential(written, beside)):
        beside = ""
    if beside:
        short = len(beside.split()) <= 8 and beside[0].isupper() and not any(c.isdigit() for c in beside)
        outside = without_titles(beside)
        states = _ROLE_LINE.match(outside) is not None or (
            CREDENTIAL.search(outside) is not None and len(beside) <= 250
        )
        if _is_a_label(beside, of_one=True) or not states and not (short and (by or titled)):
            beside = ""
    if not beside and not after.strip() and index + 1 < len(blocks):
        line = blocks[index + 1]
        a_short_line = len(line) <= 160 and SAYS.search(line) is None
        a_role = _ROLE_LINE.match(without_titles(line)) if a_short_line else None
        if a_role is not None and _MEETS.search(a_role[0]) is not None:
            a_role = None
        a_label = _is_a_label(line, of_one=not named) or _opens_a_section(blocks, index, others, ranks)
        beside = line if a_role and not a_label else ""
        if is_web and beside:
            turns = _turns_to_another(beside, written)
            beside = beside if turns is None else beside[:turns].rstrip(" ,;:—–-")
            above_the_names = posts_stand_above(blocks, index, (written, *others), surely=True)
            if above_the_names or opens_with_another(beside):
                beside = ""
    if is_web and (by_the_name := _by_the_name(blocks, index, written, others, ranks)):
        beside = by_the_name if not beside or by_the_name.startswith(beside) else beside
    if not beside and not titled:
        return None
    above = blocks[index - 1] if index and not by else ""
    if len(above) <= 40 and above.isupper() and _is_a_title(above):
        lead = f"{above} {lead}".strip()
    full = f"{lead} {written}".strip()
    return f"{full}, {beside}" if beside else full


def _is_no_credential(name: str, beside: str) -> bool:
    """Whether what stands after a `name` and a comma on a web page is an entry of a reference list, the end
    of a picture's credit ("Photo by Mara Quell, Harbor News)"), or a piece of a name."""
    return (
        not only_their_own(f"{name}, {beside}")
        or beside.count(")") > beside.count("(")
        or _A_PIECE.fullmatch(beside) is not None
    )


def _by_the_name(
    blocks: Sequence[str], index: int, name: str, others: Sequence[str], ranks: Mapping[str, int]
) -> str:
    """What a web page prints by the full `name` at `index`: under it, right after it, or at its star."""
    line = _A_BUTTON.sub("", blocks[index])
    under = blocks[index + 1] if index + 1 < len(blocks) else ""
    if _is_a_label(under, of_one=True) or (under and _opens_a_section(blocks, index, others, ranks)):
        under = ""
    return (
        after_the_name(line, name, others)
        or starred(blocks, index, name, others)
        or (lines_under(blocks, index, (name, *others), ranks) if under else "")
    )


def _is_what_they_say(blocks: Sequence[str], name: str, words: str) -> bool:
    """Whether `words`, after a name and a colon, are what the person says, as an interview prints them, and
    not who they are. Where the name opens several paragraphs so, only a line without a verb is a role."""
    if _SPOKEN.search(words) is not None:
        return True
    if SAYS.search(words) is None:
        return False
    if _ROLE_LINE.match(_WHO.split(words)[0]) is None:
        return True
    return len({block for block in blocks if block.startswith(f"{name}:")}) > 1


def _is_a_label(line: str, *, of_one: bool) -> bool:
    """Whether `line`, which holds a role, speaks about the page or of several people, and does not say what
    the person beside it is. `of_one`: only one person stands beside it."""
    if of_one and _MANY.fullmatch(line.strip()) is not None:
        return True
    role = _ROLE_WORD.search(line)
    points = _POINTS_AT_THE_PAGE.search(line)
    return role is not None and points is not None and points.start() < role.start()


def _ranks(headings: Iterable[tuple[str, int]]) -> dict[str, int]:
    """Each heading's rank, the lowest one it has."""
    ranks: dict[str, int] = {}
    for text, rank in headings:
        ranks[text] = max(rank, ranks.get(text, 0))
    return ranks


def _opens_a_section(
    blocks: Sequence[str], index: int, others: Sequence[str], ranks: Mapping[str, int]
) -> bool:
    """Whether the line under the name at `index` is the heading of what comes next: it ranks with the
    heading the names stand under ("Authors / Mara Quell / Advisor / Ines Reed"), or over the name's own."""
    rank = ranks.get(blocks[index + 1])
    if rank is None:
        return False
    if (names_own := ranks.get(blocks[index])) is not None:
        return rank < names_own
    for block in reversed(blocks[:index]):
        if (above := ranks.get(block)) is not None:
            return rank <= above
        if not any(_mentions(block, other) for other in others):
            return False
    return False


def _is_a_title(lead: str) -> bool:
    """Whether `lead` is only a role or a form of address: "Ambassador", "Chief Economist"."""
    if any(not word[0].isupper() and word not in ("of", "the", "for", "and", "at") for word in lead.split()):
        return False
    if re.search(r"[\d,:;!?]", lead):
        return False
    words = {folded(word).strip(".,") for word in lead.split()}
    return _ROLE_WORD.search(lead) is not None or bool(words & (TITLES - {"the", "mr", "mrs", "ms", "mx"}))


def _labelled(
    blocks: Sequence[str], index: int, after: str, *, stopped: bool, others: Sequence[str]
) -> str | None:
    """The labelled affiliations after a name, up to the next author, an e-mail or an unlabelled line."""
    text = after
    if not stopped:
        for line in blocks[index + 1 : index + 9]:
            if len(line) > 200 or any(_mentions(line, other) for other in others):
                break
            text += f"\n{line}"
    labels = list(_LABEL.finditer(text))
    if not labels or labels[0].start() > 260:
        return None
    kept: list[str] = []
    for position, label in enumerate(labels):
        kind = label["label"].lower()
        if kind.startswith(("e", "orcid", "address")):
            break
        stop = labels[position + 1].start() if position + 1 < len(labels) else len(text)
        value = text[label.end() : stop].split("\n")[0].strip(" ,;*")
        if kind != "role" and value and len(value) <= 160:
            kept.append(f"{label['label']}: {value}")
    return "; ".join(kept) or None


def _cut(text: str) -> str:
    if len(text) <= MAX_NOTE_CHARS:
        return text
    return text[: text.rfind(" ", 0, MAX_NOTE_CHARS + 1)].rstrip()


# --------------------------------------------------------------------------------------------
# Who wrote it, as the page shows its reader
# --------------------------------------------------------------------------------------------


def _masthead(blocks: Sequence[str], title: str | None) -> Sequence[str]:
    """The lines from the title on."""
    start = the_title_line(blocks, title)
    return () if start is None else blocks[start : start + _MASTHEAD_BLOCKS]


def under_the_title(page: SourcePage, title: str | None) -> str | None:
    """The first lines under the page's title, where a byline stands; None when the title is not found."""
    return " / ".join(_masthead(page.blocks, title)[1:])[:_MASTHEAD_CHARS].strip() or None


def has_an_author_heading(line: str) -> bool:
    """Whether `line` is a heading like "About the author"."""
    return _ABOUT_HEADING.match(line) is not None


def is_a_bio(paragraph: str) -> bool:
    """Whether `paragraph` opens with somebody and what they are or do ("Mara Quell is a fellow at ..."), or
    is a writer's own words about themselves ("I am a student at ...")."""
    if _FIRST_PERSON.match(paragraph) is not None:
        return True
    subject = _SUBJECT.match(paragraph[:_LONGEST_SUBJECT])
    return (
        subject is not None
        and CREDENTIAL.search(subject["name"]) is None
        and CREDENTIAL.search(sentences(paragraph)[0]) is not None
    )


def bylined_names(
    page: SourcePage, title: str | None, *, unnamed: bool, closing: Sequence[str] = ()
) -> tuple[str, ...]:
    """The people the page shows as its authors: "By ..." under the title, named in its "About the author",
    or signing it in one of its `closing` paragraphs ("Mara Quell, Professor of Hydrology at ...").
    When the source is `unnamed`, so no metadata names anyone, also the subject of a sentence set under the
    title ("Mara Quell is legal director of ..."). A line of a menu, a footer or a comment is not the page's
    byline (`v1-e09-t71`)."""
    names: list[str] = []
    masthead = _masthead(page.blocks, title)
    for index, block in enumerate(masthead):
        if page.own_lines is not None and block not in page.own_lines:
            continue
        if goes_on_with_by(masthead[index - 1] if index else None, block):
            continue
        opening = block[:_LONGEST_SUBJECT]
        if (byline := _BYLINE.match(block)) is not None:
            names += re.split(r"\s*(?:,\s*and\b|,|\band\b|&)\s*", byline["names"])
        elif unnamed and (subject := _SUBJECT.match(opening)) and CREDENTIAL.search(sentences(block)[0]):
            names.append(subject["name"])
    for index, block in enumerate(page.blocks):
        if (heading := _ABOUT_HEADING.match(block)) is None:
            continue
        if (named := _HEADING_OF.match(block[heading.end() :])) is not None:
            names.append(named["name"])
        rest = block[heading.end() :].strip(" :")
        if unnamed and not rest:
            names += _in_an_author_block(page.blocks, index)
        for line in (rest, *page.blocks[index + 1 : index + 1 + _ABOUT_BLOCKS]):
            if (subject := _SUBJECT.match(line[:_LONGEST_SUBJECT])) is not None:
                names.append(subject["name"])
    for signed in filter(_SIGNED.match, closing):
        if not signed.rstrip().endswith((".", "!", "?", "”")) and len(signed) <= _SIGNATURE_CHARS:
            names += [match["name"] for match in _SIGNED.finditer(signed)]
    kept: list[str] = []
    for name in (_MONTH_AFTER.sub("", " ".join(name.split()).strip(" ,")) for name in names):
        if (
            is_one_full_name(name)
            and len(name_words(name)) > 1
            and CREDENTIAL.search(name) is None
            and not any(same_person(name, other) for other in kept)
        ):
            kept.append(name)
    return tuple(kept)


def _in_an_author_block(blocks: Sequence[str], heading: int) -> list[str]:
    """The one name right under an author `heading`, with a credential under it, as an encyclopedia ends an
    entry: "Author Information / Mara Quell / Email: ... / Harbor University"."""
    name = blocks[heading + 1] if heading + 1 < len(blocks) else ""
    alone = is_a_name_line(name) and lines_under(blocks, heading + 1, (name,), ())
    return [name] if alone else []


# --------------------------------------------------------------------------------------------
# The page, and the two it may link to
# --------------------------------------------------------------------------------------------

_TAG: Final = re.compile(r"<[^>]{1,200}>")


def read_page(raw: bytes, *, content_type: str | None, url: str) -> SourcePage | None:
    """What the page in `raw`, read from `url`, holds; None when it is not HTML or does not decode."""
    facts = page_facts(raw, content_type=content_type)
    if facts is None:
        return None
    people: list[tuple[str, str]] = []
    jobs: list[HiddenJob] = []
    links = [(text, address) for text, href in facts.links if (address := _address(url, href))]
    nodes = list(json_ld_people(facts.json_ld))
    outlets = {
        _said(node.get("description"))
        for node in json_ld_nodes(facts.json_ld)
        if "Person" not in json_ld_types(node)
    }
    for node in nodes:
        name = _said(node.get("name"))
        if not name:
            continue
        employers = filter(None, (*_named(node.get("worksFor")), *_named(node.get("affiliation"))))
        description = _said(node.get("description"))
        if description in outlets or _is_about_something_else(description, name):
            description = ""
        job = HiddenJob(name, _said(node.get("jobTitle")), tuple(employers), description)
        jobs.append(job)
        people.append((name, job.said))
        if address := _address(url, _said(node.get("url"))):
            links.append((name, address))
    full_text = next(iter(facts.meta.get("citation_fulltext_html_url", [])), "")
    return SourcePage(
        facts.blocks,
        tuple(dict.fromkeys(people)),
        tuple(links),
        _address(url, full_text),
        own_lines=frozenset(line.as_printed for line in facts.own_lines),
        headings=facts.headings,
        jobs=tuple(dict.fromkeys(jobs)),
        canonical=_address(url, facts.canonical or ""),
        tagged=facts.tagged_institutions,
        is_web=True,
    )


def _is_about_something_else(description: str, name: str) -> bool:
    """Whether a hidden `description` of `name` is the outlet's own: it says "we", or opens with a subject
    that holds no word of the name: "Harbor News is the leading ..."."""
    if re.match(r"(?:We|Our|Us)\b", description) is not None:
        return True
    subject = _SUBJECT.match(description[:_LONGEST_SUBJECT])
    words = {folded(word) for word in name_words(name.replace("-", " "))}
    return subject is not None and not words & {folded(word).strip(".,") for word in subject["name"].split()}


def _said(value: object) -> str:
    """A JSON-LD string as text, its markup and entities read; several joined."""
    if isinstance(value, list):
        return ", ".join(filter(None, map(_said, cast(list[object], value))))
    return " ".join(_TAG.sub(" ", html.unescape(value)).split()) if isinstance(value, str) else ""


def _named(value: object) -> list[str]:
    entries = cast(list[object], value) if isinstance(value, list) else [value]
    return [
        _said(cast(dict[str, Any], entry).get("name") if isinstance(entry, dict) else entry)
        for entry in entries
    ]


def _address(base: str, href: str) -> str | None:
    if not href.strip():
        return None
    try:
        address = urljoin(base, href.strip()).partition("#")[0]
        parts = urlsplit(address)
        host = parts.hostname
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host or any(c.isspace() for c in address):
        return None
    return address


def _is_the_page(address: str, url: str, canonical: str | None) -> bool:
    """Whether `address` leads back to the page read from `url`: the same address, or the one the page gives
    as its own, whatever either of the two adds to it. A site may answer with "?error=..." added."""
    return any(_is_one_page(address, own) for own in (url, canonical) if own is not None)


def _is_one_page(first: str, second: str) -> bool:
    try:
        one, two = (urlsplit(canonicalize_url(address)) for address in (first, second))
    except InvalidUrlError:
        return first == second
    asked, held = ({*parse_qsl(part.query, keep_blank_values=True)} for part in (one, two))
    return (one.netloc, one.path) == (two.netloc, two.path) and (asked <= held or held <= asked)


def author_link(page: SourcePage, name: str, url: str) -> str | None:
    """The page `url` links to as `name`'s: a link whose whole text, or a JSON-LD entry whose name, is the
    author's own, on the page's own site. Never the site's front page, a search or the page itself."""
    wanted = [folded(word) for word in name_words(name)]
    if len(wanted) < 2:
        return None
    for text, address in page.links:
        if (
            [folded(word) for word in name_words(_BY_START.sub("", text))] == wanted
            and on_the_same_site(address, url)
            and urlsplit(address).path.strip("/")
            and "search" not in urlsplit(address).path.lower().split("/")
            and not _is_the_page(address, url, page.canonical)
        ):
            return address
    return None


def full_text_link(page: SourcePage, url: str) -> str | None:
    """The full text of the paper whose abstract page `url` is, as a web page: arXiv's own HTML link, or
    the page's `citation_fulltext_html_url`. None for a page that is not one, or that offers only a PDF."""
    paper = arxiv_link(url)
    if paper is None:
        address = page.full_text
        return None if address is None or _is_the_page(address, url, page.canonical) else address
    if not paper.is_abstract_page:
        return None
    for _, address in page.links:
        linked = arxiv_link(address)
        same_paper = linked is not None and linked.arxiv_id == paper.arxiv_id
        if same_paper and urlsplit(address).path.startswith("/html/"):
            return address
    return None


# --------------------------------------------------------------------------------------------
# The check
# --------------------------------------------------------------------------------------------

_SMALL_WORDS: Final = frozenset(
    ("a", "an", "the", "of", "at", "in", "on", "for", "and", "or", "to", "from", "with", "by", "as")
    + ("who", "whose", "is", "are", "its", "his", "her", "their", "that", "this")
)
_DONE_BY: Final = {
    "reporter": {"reported"},
    "writer": {"writes", "wrote"},
    "editor": {"edits", "edited"},
    "teacher": {"teaches", "taught"},
    "lecturer": {"lectures", "lectured"},
    "director": {"directs", "directed"},
    "leader": {"leads", "led"},
    "founder": {"founded", "cofounded"},
    "professor": {"prof"},
    "former": {"formerly", "previously", "was", "served", "emeritus", "emerita"},
}
"""The one step past a word's own endings: who does a thing, where the text says they do it. Never from a
noun: "Affiliation: Center for Tidal Research" makes nobody a researcher."""


def _words(text: str) -> list[str]:
    bare = folded(text).replace("ph.d", "phd")
    bare = re.sub(r"(?<=\b\w)\.(?=\w\b)", "", bare)
    bare = re.sub(r"'s\b|(?<=s)'(?=\s|$)", "", bare)
    return [word for word in re.split(r"[\W_]+", bare) if word]


def _stem(word: str) -> str:
    if len(word) > 5 and word.endswith("ies"):
        return word[:-3] + "y"
    for ending in ("ing", "ed", "es", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 4:
            return word[: -len(ending)].removesuffix("e")
    return word.removesuffix("e") if len(word) > 3 else word


def _without_article(title: str) -> str:
    return re.sub(r"^(?:the|an?)\s+", "", folded(title))


def unstated_words(credential: str, text: str) -> tuple[str, ...]:
    """The words of `credential` that `text` does not state, small words and endings aside. A title of a work
    that holds a role's word states none of its words, and a credential may name it only as a
    work: "author of The Silt Director"."""
    works = tuple(map(_without_article, titles_with_a_role(text)))
    for title in titles_with_a_role(credential) if works else ():
        if any(work.startswith(_without_article(title)) for work in works):
            credential = credential.replace(title, " ")
    text = without_titles(text)
    stated = set(_words(text))
    stems = {_stem(word) for word in stated}
    return tuple(
        word
        for word in _words(credential)
        if word not in _SMALL_WORDS
        and word not in stated
        and _stem(word) not in stems
        and not _DONE_BY.get(word, set()) & stated
    )
