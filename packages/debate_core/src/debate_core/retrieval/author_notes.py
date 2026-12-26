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
* a sole author's own words at the end of the text: "I am a student at ...".

A passage ends where it turns to somebody else (:func:`_turns_to_another`): "Mara Quell reports that Dana
Pike, chief economist at ..." gives her no title, and neither does "She is chief economist ..." after "Mara
Quell wrote to Dana Pike".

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
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import islice
from typing import Any, Final, cast
from urllib.parse import urljoin, urlsplit

from debate_core.retrieval.arxiv_abstract import arxiv_link
from debate_core.retrieval.author_names import is_one_full_name, natural_order
from debate_core.retrieval.canonical_url import InvalidUrlError, canonicalize_url
from debate_core.retrieval.citation_harvest import page_facts
from debate_core.retrieval.json_ld import json_ld_people
from debate_core.retrieval.public_suffix import registrable_domain

__all__ = [
    "MAX_NOTE_CHARS",
    "AuthorNote",
    "SourcePage",
    "author_link",
    "author_notes",
    "bylined_names",
    "full_text_link",
    "has_an_author_heading",
    "is_a_bio",
    "name_words",
    "names_in_full",
    "on_the_same_site",
    "read_page",
    "same_person",
    "says_author_at",
    "states_an_office",
    "the_title_line",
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

_TITLES: Final = frozenset(
    ("dr", "prof", "professor", "mr", "mrs", "ms", "mx", "sir", "hon", "honorable", "the", "ambassador")
    + ("amb", "senator", "sen", "rep", "representative", "governor", "gov", "judge", "justice", "gen")
    + (
        "general",
        "col",
        "colonel",
        "lt",
        "lieutenant",
        "maj",
        "major",
        "capt",
        "captain",
        "sgt",
        "adm",
        "rev",
    )
)
_SUFFIXES: Final = frozenset(("jr", "sr", "ii", "iii", "iv", "phd", "md", "jd", "esq"))
_ROLE: Final = (
    r"(?:professor|lecturer|fellow|researcher|scholar|scientist|economist|analyst|editor|writer|reporter|"
    r"journalist|correspondent|columnist|contributor|director|president|chair|chairman|chairwoman|"
    r"chairperson|chief|officer|counsel|attorney|lawyer|advis[eo]r|associate|student|candidate|intern|"
    r"(?:co-?)?founder|manager|head|lead|leader|dean|engineer|physician|ambassador|secretary|producer|"
    r"historian|consultant|strategist|specialist|expert|member|coordinator|teacher|instructor|librarian|"
    r"investigator|executive|partner|minister|judge|veteran|publisher|philosopher|physicist|"
    r"statistician|activist|organizer|geographer|surgeon|nurse|diplomat|planner|blogger|novelist|"
    r"commissioner|mayor|trustee|spokes(?:man|woman|person)|[a-z]+ologist)s?"
)
_INSTITUTION: Final = (
    r"(?:university|université|universität|college|institute|institution|cent(?:er|re)|school|foundation|"
    r"department|laboratory|lab|council|academy|association|society|ministry|project|program(?:me)?)"
)
_ROLE_WORD: Final = re.compile(rf"\b{_ROLE}\b", re.IGNORECASE)
_CREDENTIAL: Final = re.compile(rf"\b(?:{_ROLE}|{_INSTITUTION})\b", re.IGNORECASE)
_AUTHOR_AT: Final = re.compile(r"\bauthors?\s+at\b", re.IGNORECASE)
_WORK: Final = re.compile(
    r"\b(?:covers|teaches|writes (?:about|for|on)|reports (?:on|for)|works (?:at|for|as)|leads|directs|edits|"
    r"researches|studies|specializes)\b"
)
_ROLE_LINE: Final = re.compile(
    rf"(?:[\w&’'.-]+ ){{0,5}}?{_ROLE}(?:\s+emerit(?:us|a))?"
    r"(?=$|\s*[,/|(–—-]|\s+(?:at|of|for|and|with|in|on|to)\b)",
    re.IGNORECASE,
)
"""A line that opens with a role, as set under a name: "Senior Fellow, Harbor Program". Not a headline that
opens with an office and its holder ("President Reed signs ...")."""
_VERB: Final = (
    r"(?:is|was|are|were|serves|served|works|worked|writes|wrote|covers|covered|teaches|taught|leads|led|"
    r"directs|directed|holds|held|reports|reported|graduated|maintains|joined|studies|studied|researches|"
    r"specializes|founded|co-founded|edits|edited|has|earned|received|currently|previously)\b"
)
_SAYS: Final = re.compile(rf"\b(?:said\b|says\b|{_VERB})")
"""A verb that makes a line a sentence, about whoever it names, and not a role set under a name."""
_JOINT_VERB: Final = r"(?:are|were|teach|work|serve|write|lead|direct|cover|report|study)\b"
_DEGREES: Final = r"(?:,?\s*(?:\([^)]{1,60}\)|(?>(?:[A-Z][A-Za-z]{0,3}\.?){1,4})(?=[\s,(])))*+,?"
"""What may stand between a name and its verb: ", Ph.D.," or ", MT (ASCP),". Atomic and possessive: a word in
capitals splits into such pieces in many ways, and trying them all never ends on a line of them."""
_DOES: Final = rf"{_DEGREES}\s+(?:also\s+|now\s+)?{_VERB}"
_GOES_ON: Final = re.compile(
    r"(?:He|She|They|His|Her|Their|Previously|Formerly|Additionally|Prior to|Before joining|Before that)\b"
)
_NO_SENTENCE_END: Final = re.compile(
    r"(?:\b(?:[A-Z]\.)+|\b(?:Dr|Mr|Mrs|Ms|Prof|Hon|St|Jr|Sr|Inc|Gov|Sen|Rep|Gen|Lt|Col|Maj|Capt|No|vs|Ph\.D)\.)$"
)
_SENTENCE_END: Final = re.compile(r"[.!?][”\"')\]]*\s+(?=[“\"(]?[A-Z])")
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
    r"succeed(?:s|ed)|replace[sd])"
)
_THAT: Final = re.compile(
    r"\b(?:reports?|reported|writes?|wrote|written|says?|said|argue[sd]?|finds?|found|shows?|showed|shown|"
    r"believe[sd]?|warn(?:s|ed)?|note[sd]?|claim(?:s|ed)?|announce[sd]?|explain(?:s|ed)?|learn(?:s|ed)?)"
    r"(?P<that>\s+that)\b"
)
_SPOKEN_TO: Final = re.compile(
    rf"\b{_SPEAKING}\s+(?:(?:the|an?|its|then|former)\s+)*(?:{_ROLE}\s+)*(?:(?:Dr|Mr|Ms|Mrs|Prof)\.\s+)?"
    rf"(?P<name>{_NAME}|[A-ZÀ-ÖØ-Þ][\w’'-]+)"
)
_NAMED: Final = re.compile(rf"(?P<before>work(?:s|ed|ing)? with|[\w’'-]+|,)\s+(?P<name>{_NAME})")
_WITH_A_ROLE: Final = re.compile(
    rf"{_NAMED.pattern},\s+(?!(?:and|or|where|as)\b)(?:[\w&’'.-]+\s+){{0,5}}?(?i:{_ROLE})\b"
)
_ROLE_THEN_NAME: Final = re.compile(rf"\b(?:{_ROLE}\s+)+(?P<name>{_NAME})")
_NOT_A_PERSON_AFTER: Final = re.compile(
    r"at|of|for|in|from|on|the|an?|to|with|by|its|his|her|their|via|and|,|near|than|since|as|includ(?:es|ing)|"
    r"is|was|are|has|holds|held|received|earned|won|covers|covered|teaches|taught|leads|led|directs|directed|"
    r"(?:co-)?founded|edits|edited|joined|runs|ran|chairs|publishes"
)
"""What stands before the name of an institution, a place or a beat, and not before a person's: "at Harbor
News, editor of ...", against "that Dana Pike, chief economist at ..."."""
_ONLY_THEY: Final = re.compile(r"(?:They|Their)\b")
_SIGNED: Final = re.compile(
    rf"(?:^|\band\s+|;\s*)(?P<name>{_NAME}),\s+(?:[\w&’'.-]+\s+){{0,3}}?(?i:{_ROLE})\b"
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
_JOINED: Final = re.compile(r"\s*(?:,\s*and|,|and|&)\s+(?:Dr\.?\s+)?|\s*&\s*")


@dataclass(frozen=True, slots=True)
class AuthorNote:
    """One passage of a page about one author."""

    about: str
    """The author, as the caller named them."""
    text: str
    states_role: bool
    """Whether it holds a role or the work they do: more than a name, a place or an institution."""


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


# --------------------------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------------------------


def _bare(text: str) -> str:
    """`text` without accents, in one case, its apostrophes alike."""
    folded = unicodedata.normalize("NFKD", text.replace("’", "'"))
    return "".join(c for c in folded if not unicodedata.combining(c)).casefold()


def _plain(text: str) -> str:
    """`text` with accents dropped and apostrophes alike, one character for each of its own."""
    if text.isascii():
        return text
    return "".join(
        "'" if c == "’" else unicodedata.normalize("NFKD", c)[:1] if ord(c) > 127 else c for c in text
    )


def name_words(name: str) -> list[str]:
    """The words of a person's name in natural order, without titles, suffixes and points, and without the
    outlet some sites write into the name ("Mara Quell, Harbor News")."""
    before, _, after = name.partition(",")
    outlet = len(before.split()) > 1 and len(after.split()) > 1
    stated = before if outlet else natural_order(name)
    if " " not in stated.strip():
        stated = stated.replace("-", " ")
    words = [word.strip(".,()") for word in stated.replace("’", "'").split()]
    return [word for word in words if word and word.lower().replace(".", "") not in _TITLES | _SUFFIXES]


def same_person(first: str, second: str) -> bool:
    """Whether two names read as one person: the same surname, and first names that agree or one name
    wholly within the other ("Mara Quell" and "Mara Quell, Harbor News")."""
    mine, theirs = ([_bare(word) for word in name_words(name)] for name in (first, second))
    if not mine or not theirs:
        return False
    if len(mine) == 1 or len(theirs) == 1:
        return mine == theirs
    if set(mine) <= set(theirs) or set(theirs) <= set(mine):
        return True
    a, b = mine[0], theirs[0]
    return mine[-1] == theirs[-1] and (a == b or (min(len(a), len(b)) == 1 and a[0] == b[0]))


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


def _mentions(block: str, name: str, *, first_name_alone: bool = False) -> list[tuple[int, int]]:
    """Where `block` names the author: in full, or by a surname no other first name stands before."""
    words, text = [_plain(word) for word in name_words(name)], _plain(block)
    if not words or words[-1].casefold() not in text.casefold() and not first_name_alone:
        return []
    full = _full_name(name)
    found = re.finditer(full, text, re.IGNORECASE) if full is not None else ()
    spans = [match.span() for match in islice(found, _MENTIONS_READ)]
    for single in [words[-1], *([words[0]] if first_name_alone else [])]:
        if len(single) < 2:
            continue
        alone = re.finditer(rf"(?<![\w-]){re.escape(single)}(?!\w)", text)
        for match in islice(alone, 2 * _MENTIONS_READ):
            if any(start <= match.start() < end for start, end in spans):
                continue
            before = text[max(0, match.start() - 80) : match.start()].split()
            previous = before[-1].strip("“\"'(") if before else ""
            is_name = re.fullmatch(r"[A-Z][a-zA-Z'-]*\.?", previous) is not None
            if not is_name or _bare(previous).strip(".") in _TITLES:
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
    rest = [
        other
        for other in others
        if not same_person(other, name) and not _bare(other).startswith(_bare(name).strip())
    ][:_OTHERS_READ]
    entries = [f"{stated}: {said}" for stated, said in page.people if said and same_person(stated, name)]
    subject: list[str] = []
    beside: list[str] = []
    their_bio = their_own_page
    for index, block in enumerate(page.blocks):
        spans = _mentions(block, name, first_name_alone=their_bio)
        their_bio = their_own_page
        named = [found for other in rest for found in _mentions(block, other)] if spans else []
        for span in spans:
            if said := _sentences_about(page.blocks, index, span, name, named):
                subject.append(said)
                their_bio = True
            elif said := _set_beside(page.blocks, index, span, rest, named):
                beside.append(said)
    if not rest:
        subject += [text for text in closing if _FIRST_PERSON.match(text)]
    ordered = (*entries, *sorted(subject, key=lambda said: not _states_role(said)), *beside)
    texts = list(dict.fromkeys(_cut(_without_author_at(" ".join(text.split()))) for text in ordered))
    texts = [text for text in texts if text][:_NOTES_KEPT]
    return tuple(
        AuthorNote(name, text, _states_role(text))
        for text in texts
        if not any(text != other and text in other for other in texts)
    )


def says_author_at(text: str) -> bool:
    """Whether `text` holds a site's own boilerplate for whoever has an account there: "Author at Harbor
    News". It is never a credential (the PM's ruling of 2026-12-26)."""
    return _AUTHOR_AT.search(text) is not None


def _without_author_at(note: str) -> str:
    """`note` without a sentence that says "author at" a site and no role besides."""
    if not says_author_at(note):
        return note
    return " ".join(said for said in _sentences(note) if not says_author_at(said) or _states_role(said))


def states_an_office(text: str) -> bool:
    """Whether `text` holds a role's word or an institution's: "Staff Writer", "Harbor Institute"."""
    return _CREDENTIAL.search(text) is not None


def _states_role(text: str) -> bool:
    return _ROLE_WORD.search(text) is not None or _WORK.search(text) is not None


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
    first, *after = _sentences(block[start : start + _READ_AHEAD])
    if (turns := _turns_to_another(first, name)) is not None:
        first = first[:turns].rstrip(" ,;:—–-")
        return first if _CREDENTIAL.search(first) or _states_role(first) else None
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
    for pattern in (_SPOKEN_TO, _WITH_A_ROLE, _ROLE_THEN_NAME):
        places += [match.start() for match in pattern.finditer(sentence) if _is_another(match, name)]
    return min(places, default=None)


def _names_only_another(sentences: Sequence[str], name: str) -> bool:
    """Whether the last of `sentences` names somebody besides `name`, and none of them gives `name` a role,
    so that "She" after them may be either of the two."""
    return not any(map(_states_role, sentences)) and any(
        _is_another(match, name) for match in _NAMED.finditer(sentences[-1])
    )


def _is_another(match: re.Match[str], name: str) -> bool:
    """Whether the name in `match` is a person's, and not `name`'s."""
    before = match.groupdict().get("before", "").casefold()
    return (
        _NOT_A_PERSON_AFTER.fullmatch(before) is None
        and _CREDENTIAL.search(match["name"]) is None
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
) -> str | None:
    """What a byline, a list of authors or a heading sets beside the author's name."""
    block = blocks[index]
    end = min((start for start, _ in named if start >= span[1]), default=len(block))
    before, written, after = block[: span[0]], block[span[0] : span[1]], block[span[1] : end]
    if labelled := _labelled(blocks, index, after, stopped=end < len(block), others=others):
        return f"{written}. {labelled}"
    by = _BY_START.match(before) is not None
    lead = _BY_START.sub("", before).strip(" \t—–-")
    if any(stop <= span[0] for _, stop in named):
        lead = ""
    titled = 0 < len(lead) <= 60 and _is_a_title(lead)
    if lead and not titled:
        return None
    stated = re.match(r"\s*[,/|(–—:-]\s*(?P<beside>\S.*)", after)
    beside = _sentences(stated["beside"][:_READ_AHEAD])[0] if stated is not None else ""
    beside = beside[: _turns_to_another(beside, written)]
    beside = re.sub(r"[\s,;&]*(?:\band)?[\s,;&]*$", "", beside)
    if beside:
        short = len(beside.split()) <= 8 and beside[0].isupper() and not any(c.isdigit() for c in beside)
        states = _ROLE_LINE.match(beside) is not None or (
            _CREDENTIAL.search(beside) is not None and len(beside) <= 250
        )
        if not states and not (short and (by or titled)):
            beside = ""
    if not beside and not after.strip() and index + 1 < len(blocks):
        line = blocks[index + 1]
        a_role = len(line) <= 160 and _ROLE_LINE.match(line) and _SAYS.search(line) is None
        beside = line if a_role else ""
    if not beside and not titled:
        return None
    above = blocks[index - 1] if index and not by else ""
    if len(above) <= 40 and above.isupper() and _is_a_title(above):
        lead = f"{above} {lead}".strip()
    full = f"{lead} {written}".strip()
    return f"{full}, {beside}" if beside else full


def _is_a_title(lead: str) -> bool:
    """Whether `lead` is only a role or a form of address: "Ambassador", "Chief Economist"."""
    if any(not word[0].isupper() and word not in ("of", "the", "for", "and", "at") for word in lead.split()):
        return False
    if re.search(r"[\d,:;!?]", lead):
        return False
    words = {_bare(word).strip(".,") for word in lead.split()}
    return _ROLE_WORD.search(lead) is not None or bool(words & (_TITLES - {"the", "mr", "mrs", "ms", "mx"}))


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


def _sentences(text: str) -> list[str]:
    parts: list[str] = []
    start = 0
    for end in _SENTENCE_END.finditer(text):
        stop = end.start() + 1
        if _NO_SENTENCE_END.search(text, max(start, stop - 40), stop) is None:
            parts.append(text[start : end.end()].strip())
            start = end.end()
    parts.append(text[start:].strip())
    return [part for part in parts if part] or [""]


def _cut(text: str) -> str:
    if len(text) <= MAX_NOTE_CHARS:
        return text
    return text[: text.rfind(" ", 0, MAX_NOTE_CHARS + 1)].rstrip()


# --------------------------------------------------------------------------------------------
# Who wrote it, as the page shows its reader
# --------------------------------------------------------------------------------------------


def _letters(text: str) -> str:
    return "".join(c for c in _bare(text) if c.isalnum())


def _masthead(blocks: Sequence[str], title: str | None) -> Sequence[str]:
    """The lines from the title on."""
    start = the_title_line(blocks, title)
    return () if start is None else blocks[start : start + _MASTHEAD_BLOCKS]


def the_title_line(blocks: Sequence[str], title: str | None) -> int | None:
    """Which of `blocks` is the title: the last place the first half of the page sets it as a line."""
    wanted = [_letters(part) for part in _title_forms(title or "")]
    if not any(wanted):
        return None
    longest = len(title or "") + 80
    places = [
        index
        for index, block in enumerate(blocks[: max(len(blocks) // 2, 40)])
        if len(block) <= longest and _is_the_title(_letters(block), wanted)
    ]
    return places[-1] if places else None


def _title_forms(title: str) -> tuple[str, ...]:
    """`title`, and without the site's name metadata often adds ("Silt Rises | Harbor News")."""
    return title, *(title.rpartition(mark)[0] for mark in (" | ", " - ", " – ", " — ") if mark in title)


def _is_the_title(line: str, forms: Sequence[str]) -> bool:
    return any(line == form or (len(form) >= 20 and line.startswith(form[:60])) for form in forms if form)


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
        and _CREDENTIAL.search(subject["name"]) is None
        and _CREDENTIAL.search(_sentences(paragraph)[0]) is not None
    )


def bylined_names(
    page: SourcePage, title: str | None, *, unnamed: bool, closing: Sequence[str] = ()
) -> tuple[str, ...]:
    """The people the page shows as its authors: "By ..." under the title, named in its "About the author",
    or signing it in one of its `closing` paragraphs ("Mara Quell, Professor of Hydrology at ...").
    When the source is `unnamed`, so no metadata names anyone, also the subject of a sentence set under the
    title ("Mara Quell is legal director of ...")."""
    names: list[str] = []
    for block in _masthead(page.blocks, title):
        opening = block[:_LONGEST_SUBJECT]
        if (byline := _BYLINE.match(block)) is not None:
            names += re.split(r"\s*(?:,\s*and\b|,|\band\b|&)\s*", byline["names"])
        elif unnamed and (subject := _SUBJECT.match(opening)) and _CREDENTIAL.search(_sentences(block)[0]):
            names.append(subject["name"])
    for index, block in enumerate(page.blocks):
        if (heading := _ABOUT_HEADING.match(block)) is None:
            continue
        if (named := _HEADING_OF.match(block[heading.end() :])) is not None:
            names.append(named["name"])
        rest = block[heading.end() :].strip(" :")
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
            and _CREDENTIAL.search(name) is None
            and not any(same_person(name, other) for other in kept)
        ):
            kept.append(name)
    return tuple(kept)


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
    links = [(text, address) for text, href in facts.links if (address := _address(url, href))]
    for node in json_ld_people(facts.json_ld):
        name = _said(node.get("name"))
        if not name:
            continue
        stated = [
            _said(node.get("jobTitle")),
            *_named(node.get("worksFor")),
            *_named(node.get("affiliation")),
            _said(node.get("description")),
        ]
        people.append((name, "; ".join(dict.fromkeys(filter(None, stated)))))
        if address := _address(url, _said(node.get("url"))):
            links.append((name, address))
    full_text = next(iter(facts.meta.get("citation_fulltext_html_url", [])), "")
    return SourcePage(facts.blocks, tuple(dict.fromkeys(people)), tuple(links), _address(url, full_text))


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


def _site(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return registrable_domain(host) or host


def on_the_same_site(first: str, second: str) -> bool:
    """Whether two addresses are on one site: the same registrable domain."""
    return bool(_site(first)) and _site(first) == _site(second)


def _is_the_page(address: str, url: str) -> bool:
    try:
        return canonicalize_url(address) == canonicalize_url(url)
    except InvalidUrlError:
        return address == url


def author_link(page: SourcePage, name: str, url: str) -> str | None:
    """The page `url` links to as `name`'s: a link whose whole text, or a JSON-LD entry whose name, is the
    author's own, on the page's own site. Never the site's front page, a search or the page itself."""
    wanted = [_bare(word) for word in name_words(name)]
    if len(wanted) < 2:
        return None
    for text, address in page.links:
        if (
            [_bare(word) for word in name_words(_BY_START.sub("", text))] == wanted
            and on_the_same_site(address, url)
            and urlsplit(address).path.strip("/")
            and "search" not in urlsplit(address).path.lower().split("/")
            and not _is_the_page(address, url)
        ):
            return address
    return None


def full_text_link(page: SourcePage, url: str) -> str | None:
    """The full text of the paper whose abstract page `url` is, as a web page: arXiv's own HTML link, or
    the page's `citation_fulltext_html_url`. None for a page that is not one, or that offers only a PDF."""
    paper = arxiv_link(url)
    if paper is None:
        address = page.full_text
        return address if address is not None and not _is_the_page(address, url) else None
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
    bare = _bare(text).replace("ph.d", "phd")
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


def unstated_words(credential: str, text: str) -> tuple[str, ...]:
    """The words of `credential` that `text` does not state, small words and endings aside."""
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
