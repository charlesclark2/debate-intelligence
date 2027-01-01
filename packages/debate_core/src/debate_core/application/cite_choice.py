"""`cite.choose`: a model picks a cite's author and date among those harvested, and its quals (`v1-e09-t20`).

The rules of :mod:`~debate_core.application.citation_service` take each field from the highest source
that states one. Where they choose wrong (a site's editor in a meta tag over the byline's author, a
page's modified date over its published one), or where the page states the author's qualifications
only in prose, the deterministic cite has nothing better. :class:`CiteChooser` shows `cite.choose`
(:data:`CITE_CHOOSE_PROMPT_ID`) the cite's harvested candidates and a few numbered regions of the
source (:mod:`debate_core.retrieval.cite_regions`), on the `high_volume` route, and applies what it
answers (:class:`CiteChoice`):

* **the author**: one of the listed author candidates by number, or the full names a region states;
* **the date**: one of the listed date candidates by number, at that candidate's precision;
* **quals**: for each of up to :data:`MAX_AUTHORS_WITH_QUALS` authors, a short paraphrase of the role
  and institution the cited regions state (the coach's ruling, 2026-12-15: a model's paraphrase, about
  twenty words an author, the role the page states even when it is a later one).

## What it may never do

It never writes a field no source states. A name must stand, as whole words, in the region it cites,
and hold no digit. Nor may a name start with a sign, be a link's text ("More by this author") or
join two people, and a listed candidate that holds one, or a one-word name the cite does not already
have, is refused the same way (`v1-e09-t41`). A date is one of the candidates the page or Crossref
stated. An organization as author takes no quals. An answer that breaks any of this is repaired once and
then refused (:func:`choice_problems`).

**Every word of an author's quals must stand in what the cited regions say about that author**
(`v1-e09-t42`): the text of a region that is about them, or the sentences of another region with them as
the subject (:func:`~debate_core.retrieval.author_notes.author_notes`). So a role the page gives to someone
it quotes, or one it never states ("researcher", from an affiliation alone), is refused; an institution
alone is given as just that. Small words and endings aside
(:func:`~debate_core.retrieval.author_notes.unstated_words`). After the one repair, an author's quals that
still break a rule are left out, and the rest of the answer is used.

**A past role is written as one** (`v1-e09-t52`): a role the page's sentences give as past ("was a
researcher at ...") is marked "former" by code, unless the author's own linked page states it as present.
When a page gives it as both and they cannot be told apart, the author has no quals. No text shown to the
model changes for this.

## Provenance

A field the answer changes is recorded with the source `model` (``CitationFieldSource.MODEL``), which
the domain refuses ever to mark verified, and a `raw` naming the prompt version and the candidate or
regions it came from (``cite.choose@1.0.0: author candidate 2 (meta_tag: Jane Smith)``). A field the
answer leaves as it was keeps its source and verification. Changing the authors clears credentials
the answer does not write again, since they described someone else.

**The same people are no change** (`v1-e09-t41`). When the cite's authors are verified and the answer names
the same people in another order or spelling (:func:`~debate_core.retrieval.author_names.person_key`), the
verified field stays as it was, and quals written for the answer's order go to the right person. An answer
that adds, replaces or drops a person is taken, unverified.

## The credentials alone (`v1-e42-t10`)

A caller may take only the credentials. The request is the same, so what was measured of a version holds, and
the answer is checked and repaired by the same rules. What it says of the author and the date is then
dropped, and each author's quals are kept only for the one author of the cite they are about, and checked
again as that author's.

## Failing open

A cite is never refused for its choice. A refused answer, a model that cannot be asked, a call nobody
recorded, and a call the budget guard refuses all keep the deterministic cite, with a warning and the
error's code on the :class:`ChoiceOutcome`. What nobody expected is
:meth:`~debate_core.application.citation_service.CitationService.resolve`'s to catch. A prompt that is not
registered is a broken build, and :class:`CiteChooser` refuses to be built with it.

## Which version is asked

:func:`cite_chooser` says, for every program that cuts cards.

## What it never holds

Evidence text. The answer holds candidate and region numbers, names and a short qualification; the
regions it reads are shown to it, never copied from its answer.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from pydantic import Field

from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.errors import DomainError, OutputProblem, error_code_of
from debate_core.application.model_errors import ModelOutputError, ValidationPolicy
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import Citation, CitationField
from debate_core.domain.base import DomainModel, NonEmptyText
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.domain.model_contracts import ModelPrompt, TaskClass
from debate_core.domain.provenance import GeneratedArtifactMetadata
from debate_core.retrieval.author_names import is_one_full_name, natural_order, person_key
from debate_core.retrieval.author_notes import (
    SourcePage,
    author_notes,
    names_in_full,
    says_author_at,
    unstated_words,
)
from debate_core.retrieval.citation_harvest import CitationCandidates, parse_stated_date
from debate_core.retrieval.cite_regions import LINE_BREAK, CiteRegion, LinkedPage, RegionKind
from debate_core.retrieval.credential_dates import (
    Said,
    names_only_past_roles,
    roles_as_the_page_dates_them,
)
from debate_core.retrieval.person_names import same_person
from debate_core.retrieval.printed_credentials import PrintedNames, only_their_own

__all__ = [
    "CITE_CHOOSE_POLICY",
    "CITE_CHOOSE_PROMPT_ID",
    "CITE_CHOOSE_PROMPT_VERSION",
    "CITE_CHOOSE_TASK_CLASS",
    "MAX_AUTHORS_WITH_QUALS",
    "MAX_NAMED_AUTHORS",
    "MAX_QUALS_WORDS",
    "PROMOTED_CITE_CHOOSE_VERSION",
    "AuthorOffer",
    "AuthorQuals",
    "ChoiceOutcome",
    "CiteChoice",
    "CiteChooser",
    "CiteOffer",
    "DateOffer",
    "NameInRegion",
    "WrittenQuals",
    "apply_choice",
    "choice_problems",
    "cite_chooser",
    "cite_offer",
]

logger = logging.getLogger(__name__)

CITE_CHOOSE_PROMPT_ID: Final = "cite.choose"
"""The registered prompt a cite's choice is asked of (`prompts/cite/choose.md`)."""

CITE_CHOOSE_PROMPT_VERSION: Final = "1.1.0"
"""The version a :class:`CiteChooser` asks unless it is built with another. It promotes nothing: what a
composition root asks is :func:`cite_chooser`'s to say."""

PROMOTED_CITE_CHOOSE_VERSION: Final[str | None] = "1.1.0"
"""The promoted version of `cite.choose`, which a cut with no other version set asks for its cite, or None:
it then asks no model (`v1-e42-t10`). It is `config/promoted.yaml`'s pin, and a test refuses either changed
alone."""

CITE_CHOOSE_TASK_CLASS: Final = TaskClass.HIGH_VOLUME
"""A short, cheap call: Haiku 4.5 on Bedrock (the PM's ruling, 2026-12-15)."""

CITE_CHOOSE_POLICY: Final = ValidationPolicy(fail_closed=False)
"""A choice writes no evidence, so a refused answer keeps the deterministic cite."""

MAX_QUALS_WORDS: Final = 30
"""The longest quals an author may have, in words: the coach's "about twenty", with room."""

MAX_AUTHORS_WITH_QUALS: Final = 3
MAX_NAMED_AUTHORS: Final = 6


class NameInRegion(DomainModel):
    """One author's full name, as a region states it."""

    region: int = Field(ge=1, description="The number of the region that states the name.")
    name: NonEmptyText = Field(max_length=100, description="The author's full name, as the region writes it.")


class AuthorQuals(DomainModel):
    """One author's qualifications, paraphrased from the regions cited."""

    author: int = Field(ge=1, description="Which of the cite's authors, counting from 1, in cite order.")
    quals: NonEmptyText = Field(max_length=300, description="The author's role and institution, in brief.")
    regions: tuple[int, ...] = Field(
        min_length=1, max_length=3, description="The numbers of the regions that state them."
    )


class CiteChoice(DomainModel):
    """`cite.choose`'s output schema."""

    author_candidate: int | None = Field(
        default=None, ge=1, description="The number of the listed author candidate that is right, if one is."
    )
    author_names: tuple[NameInRegion, ...] = Field(
        default=(),
        max_length=MAX_NAMED_AUTHORS,
        description="The authors' full names as regions state them, when no candidate is right.",
    )
    date_candidate: int | None = Field(
        default=None,
        ge=1,
        description="The number of the listed date candidate that is the publication date.",
    )
    quals: tuple[AuthorQuals, ...] = Field(
        default=(), max_length=MAX_AUTHORS_WITH_QUALS, description="Each author's qualifications."
    )


@dataclass(frozen=True, slots=True)
class AuthorOffer:
    """One author candidate: the names, whether they are organizations, and where they were read."""

    names: tuple[str, ...]
    organizations: bool
    source: CitationFieldSource
    raw: str


@dataclass(frozen=True, slots=True)
class DateOffer:
    """One date candidate: the moment, its precision, and where it was read."""

    moment: datetime
    precision: DatePrecision
    source: CitationFieldSource
    raw: str


@dataclass(frozen=True, slots=True)
class CiteOffer:
    """What one call is shown: the author and date candidates, the cite's own value first, and the regions."""

    authors: tuple[AuthorOffer, ...]
    dates: tuple[DateOffer, ...]
    regions: tuple[CiteRegion, ...]
    cite_has_authors: bool = True
    """Whether the first author candidate is the cite's own, which an answer naming no author keeps."""
    signers: tuple[str, ...] = ()
    """People who only sign the source, in a list of signers: none of them may be named as its author
    (`v1-e09-t59`)."""
    printed_names: PrintedNames | None = None
    """What a PDF's first pages print with each name on them (`v1-e09-t102`). Not shown: an answer about an
    author whom no rule found is checked against it, where the region shows the same words."""


@dataclass(frozen=True, slots=True)
class WrittenQuals:
    """The quals a checked answer wrote for one author, and where it read them (`v1-e09-t52`)."""

    author: str
    quals: str
    passages: tuple[str, ...]
    """What the regions say about this author."""
    read_on: LinkedPage | None = None
    """The page beyond the source that states them; None for the source itself."""
    names_only_past_roles: bool = False
    the_shown_bio_differs: bool = False
    """Whether only the source's hidden data states them, and the bio it shows gives another role."""


@dataclass(frozen=True, slots=True)
class ChoiceOutcome:
    """The cite after the choice, the fields it changed, and why it fell open, when it did."""

    citation: Citation
    fields: tuple[str, ...] = ()
    warning: str | None = None
    code: str | None = None
    model: GeneratedArtifactMetadata | None = None
    quals: tuple[WrittenQuals, ...] = ()


_MODEL: Final = CitationFieldSource.MODEL
_NONE_LISTED: Final = "(none)"
_FELL_OPEN: Final = "the cite keeps its harvested values"


def cite_offer(
    citation: Citation,
    candidates: CitationCandidates,
    regions: Sequence[CiteRegion],
    *,
    signers: Sequence[str] = (),
) -> CiteOffer:
    """The candidates `citation`'s choice is among: its own value first, then each harvested one, once. A
    revised entry's date is its revision's, so no other is offered (`v1-e09-t82`)."""
    authors: list[AuthorOffer] = []
    if (names := citation.authors.value) is not None:
        authors.append(
            AuthorOffer(
                tuple(names),
                citation.authors_are_organizations,
                citation.authors.source,
                citation.authors.raw or "",
            )
        )
    for harvested, organizations in (
        *((candidate, False) for candidate in candidates.authors),
        *((candidate, True) for candidate in candidates.organization_authors),
    ):
        if not any(
            offer.names == harvested.value and offer.organizations == organizations for offer in authors
        ):
            authors.append(
                AuthorOffer(tuple(harvested.value), organizations, harvested.source, harvested.raw)
            )
    dates: list[DateOffer] = []
    if (moment := citation.published_at.value) is not None:
        dates.append(
            DateOffer(
                moment,
                citation.published_at_precision,
                citation.published_at.source,
                citation.published_at.raw or "",
            )
        )
    others = candidates if candidates.revision is None else CitationCandidates()
    for harvested, precision in (
        *((candidate, DatePrecision.DAY) for candidate in others.published_at),
        *((candidate, DatePrecision.MONTH) for candidate in others.published_months),
    ):
        if not any(offer.moment == harvested.value and offer.precision is precision for offer in dates):
            dates.append(DateOffer(harvested.value, precision, harvested.source, harvested.raw))
    return CiteOffer(
        authors=tuple(authors),
        dates=tuple(dates),
        regions=tuple(regions),
        cite_has_authors=citation.authors.is_present,
        signers=tuple(
            name
            for name in signers
            if not any(same_person(name, written) for offer in authors for written in offer.names)
        ),
        printed_names=candidates.printed_names,
    )


def _chosen_authors(answer: CiteChoice, offer: CiteOffer) -> tuple[tuple[str, ...], bool] | None:
    """The authors `answer` leaves the cite with, and whether they are organizations; None when the
    answer names a candidate that is not listed."""
    if answer.author_candidate is not None:
        if answer.author_candidate > len(offer.authors):
            return None
        chosen = offer.authors[answer.author_candidate - 1]
        return chosen.names, chosen.organizations
    if answer.author_names:
        return tuple(_one_line(named.name) for named in answer.author_names), False
    if offer.cite_has_authors and offer.authors:
        return offer.authors[0].names, offer.authors[0].organizations
    return (), False


def _problem(loc: tuple[str | int, ...], kind: str, msg: str) -> OutputProblem:
    return OutputProblem(loc=loc, type=kind, msg=msg)


def _stands_in(words: str, text: str) -> bool:
    """Whether `words` stand in `text` as whole words, case and spacing aside."""
    return re.search(rf"(?<!\w){re.escape(_one_line(words))}(?!\w)", text, re.IGNORECASE) is not None


def choice_problems(answer: CiteChoice, offer: CiteOffer) -> list[OutputProblem]:
    """What a schema-valid answer must also satisfy before any of it is used. Never quotes the answer."""
    problems: list[OutputProblem] = []
    regions = len(offer.regions)
    if answer.author_candidate is not None and answer.author_candidate > len(offer.authors):
        problems.append(
            _problem(("author_candidate",), "out_of_range", "the number of a listed author candidate")
        )
    elif answer.author_candidate is not None and not _names_people(answer.author_candidate, offer):
        problems.append(
            _problem(("author_candidate",), "not_a_name", "a listed candidate that holds only full names")
        )
    if answer.author_candidate is not None and answer.author_names:
        problems.append(
            _problem(
                ("author_names",), "both_ways", "an author candidate or names a region states, never both"
            )
        )
    for index, named in enumerate(answer.author_names):
        if named.region > regions:
            problems.append(
                _problem(("author_names", index, "region"), "out_of_range", "the number of a listed region")
            )
        elif any(character.isdigit() for character in named.name) or not is_one_full_name(named.name):
            problems.append(
                _problem(
                    ("author_names", index, "name"), "not_a_name", "a person's full name, with no number"
                )
            )
        elif not _stands_in(named.name, offer.regions[named.region - 1].text):
            problems.append(
                _problem(
                    ("author_names", index, "name"),
                    "not_in_region",
                    "the name as whole words of the region cited",
                )
            )
        elif any(same_person(named.name, signer) for signer in offer.signers):
            problems.append(
                _problem(
                    ("author_names", index, "name"),
                    "a_signer",
                    "who wrote it: a signer is no author",
                )
            )
    if answer.date_candidate is not None and answer.date_candidate > len(offer.dates):
        problems.append(
            _problem(("date_candidate",), "out_of_range", "the number of a listed date candidate")
        )
    if answer.quals:
        problems += _quals_problems(answer, offer)
    return problems


def _names_people(number: int, offer: CiteOffer) -> bool:
    """Whether listed author candidate `number` holds only full names, the cite's own names aside."""
    chosen = offer.authors[number - 1]
    own = offer.authors[0].names if offer.cite_has_authors else ()
    return chosen.organizations or all(name in own or is_one_full_name(name) for name in chosen.names)


def _quals_problems(answer: CiteChoice, offer: CiteOffer) -> list[OutputProblem]:
    chosen = _chosen_authors(answer, offer)
    if chosen is None:
        return []
    names, organizations = chosen
    if organizations or not names:
        return [_problem(("quals",), "no_person_author", "quals are written for person authors only")]
    problems: list[OutputProblem] = []
    seen: set[int] = set()
    for index, quals in enumerate(answer.quals):
        if quals.author > len(names):
            problems.append(
                _problem(
                    ("quals", index, "author"), "out_of_range", "the number of one of the cite's authors"
                )
            )
            continue
        if quals.author in seen:
            problems.append(
                _problem(("quals", index, "author"), "repeated_author", "each author's quals once")
            )
            continue
        seen.add(quals.author)
        if any(region > len(offer.regions) for region in quals.regions):
            problems.append(
                _problem(("quals", index, "regions"), "out_of_range", "the numbers of listed regions")
            )
            continue
        if len(quals.quals.split()) > MAX_QUALS_WORDS:
            problems.append(
                _problem(("quals", index, "quals"), "too_long", f"at most {MAX_QUALS_WORDS} words an author")
            )
            continue
        if says_author_at(quals.quals):
            problems.append(
                _problem(
                    ("quals", index, "quals"),
                    "author_at_a_site",
                    'a role or an institution: "author at" a site is no qualification',
                )
            )
        elif unstated_words(quals.quals, _said_of(names[quals.author - 1], quals.regions, names, offer)):
            problems.append(
                _problem(
                    ("quals", index, "quals"),
                    "not_said_of_the_author",
                    "only words the cited regions say about this author: the institution alone when no "
                    "role is stated, and no quals for an author the regions say nothing about",
                )
            )
    return problems


def _said_of(name: str, regions: Sequence[int], names: Sequence[str], offer: CiteOffer) -> str:
    """What the cited `regions` say about the author `name`, one of the cite's `names`."""
    return "\n".join(
        text
        for number in regions
        for text in _of(offer.regions[number - 1], name, names, offer.printed_names)
    )


def _of(
    region: CiteRegion, name: str, names: Sequence[str], printed: PrintedNames | None = None
) -> list[str]:
    """What `region` says about the author `name`, one of the cite's `names`."""
    if region.about is not None:
        return [region.text] if same_person(region.about, name) else []
    on_a_page = region.kind is RegionKind.UNDER_TITLE
    lines = SourcePage(tuple(region.text.split(LINE_BREAK)), headings=region.headings, is_web=on_a_page)
    closing = (region.text,) if region.kind is RegionKind.CLOSING else ()
    said = [note.text for note in author_notes(lines, name, names, closing=closing)]
    if printed is None or region.linked is not None or not names_in_full(name, region.text):
        return said
    shown = [text for text in printed.about(name, names) if not unstated_words(text, region.text)]
    return [*filter(None, map(only_their_own, said)), *shown]


def _said_by_page(name: str, names: Sequence[str], offer: CiteOffer) -> tuple[Said, Said, Said]:
    """What is said about the author `name` by the source, by the author's own page, and by the full text."""
    pages: list[Said] = []
    for page in (None, LinkedPage.AUTHORS_OWN, LinkedPage.FULL_TEXT):
        of_the_page = [region for region in offer.regions if region.linked is page]
        seen, unseen = (
            "\n".join(
                text
                for region in of_the_page
                if region.hidden is hidden
                for text in _of(region, name, names, offer.printed_names)
            )
            for hidden in (False, True)
        )
        pages.append(Said(seen, unseen))
    source, own, full_text = pages
    return source, own, full_text


def _with_past_roles_marked(answer: CiteChoice, offer: CiteOffer, here: str | None) -> CiteChoice:
    """`answer` with each role its page gives as past marked "former" (`v1-e09-t52`).

    An author whose page gives the role as past and as present both has no quals."""
    chosen = _chosen_authors(answer, offer) if answer.quals else None
    if chosen is None:
        return answer
    names = chosen[0]
    kept: list[AuthorQuals] = []
    for quals in answer.quals:
        source, own, full_text = _said_by_page(names[quals.author - 1], names, offer)
        article = Said(f"{source.visible}\n{full_text.visible}", f"{source.hidden}\n{full_text.hidden}")
        told = roles_as_the_page_dates_them(_one_line(quals.quals), article, own, here=here)
        if told is not None:
            kept.append(quals.model_copy(update={"quals": told}))
    return answer.model_copy(update={"quals": tuple(kept)})


def _written(answer: CiteChoice, offer: CiteOffer) -> tuple[WrittenQuals, ...]:
    """Each author's quals in a checked `answer`, with the page they were read on.

    The author's own page counts when it states all of them, though the source may too: what it says is as of
    the day it was fetched."""
    chosen = _chosen_authors(answer, offer) if answer.quals else None
    if chosen is None:
        return ()
    names = chosen[0]
    written: list[WrittenQuals] = []
    for quals in answer.quals:
        name, text = names[quals.author - 1], _one_line(quals.quals)
        source, own, full_text = _said_by_page(name, names, offer)
        read_on = next(
            (
                page
                for page, said in (
                    (LinkedPage.AUTHORS_OWN, own),
                    (None, source),
                    (LinkedPage.FULL_TEXT, full_text),
                )
                if not unstated_words(text, f"{said.visible}\n{said.hidden}")
            ),
            LinkedPage.AUTHORS_OWN if own.visible or own.hidden else None,
        )
        article = Said(f"{source.visible}\n{full_text.visible}", f"{source.hidden}\n{full_text.hidden}")
        written.append(
            WrittenQuals(
                author=name,
                quals=text,
                passages=source.passages_with(text),
                read_on=read_on,
                names_only_past_roles=names_only_past_roles(text, article, own),
                the_shown_bio_differs=source.is_only_hidden(text),
            )
        )
    return tuple(written)


def _without_refused_quals(answer: CiteChoice, offer: CiteOffer) -> CiteChoice:
    """`answer` without the quals that break a rule, which one repair did not put right."""
    if not answer.quals:
        return answer
    places = [problem.loc for problem in _quals_problems(answer, offer)]
    if ("quals",) in places:
        return answer.model_copy(update={"quals": ()})
    refused = {place[1] for place in places}
    kept = tuple(quals for index, quals in enumerate(answer.quals) if index not in refused)
    return answer.model_copy(update={"quals": kept})


def _credentials_alone(answer: CiteChoice, offer: CiteOffer) -> CiteChoice:
    """`answer` with nothing but its quals, each for the one author of the cite it names (`v1-e42-t10`).

    An author the cite does not have, or one that could be two of its authors, gets none."""
    chosen = _chosen_authors(answer, offer) if answer.quals else None
    if chosen is None or not offer.cite_has_authors:
        return CiteChoice()
    named, own = chosen[0], offer.authors[0].names
    kept: list[AuthorQuals] = []
    for quals in answer.quals:
        places = [place for place, name in enumerate(own) if same_person(name, named[quals.author - 1])]
        if len(places) == 1 and sum(same_person(own[places[0]], other) for other in named) == 1:
            kept.append(quals.model_copy(update={"author": places[0] + 1}))
    return CiteChoice(quals=tuple(kept))


def _places_in(chosen: tuple[str, ...], names: tuple[str, ...]) -> list[int] | None:
    """Where each of `chosen` stands in `names`, when the two are the same people; else None."""
    waiting = list(enumerate(map(person_key, names)))
    places: list[int] = []
    for key in map(person_key, chosen):
        found = next((entry for entry in waiting if entry[1] == key), None)
        if found is None:
            return None
        waiting.remove(found)
        places.append(found[0])
    return None if waiting else places


def apply_choice(
    citation: Citation, answer: CiteChoice, offer: CiteOffer, *, prompt_version: str
) -> tuple[Citation, tuple[str, ...]]:
    """`citation` with what a checked `answer` chose, and the names of the fields it changed."""
    tag = f"{CITE_CHOOSE_PROMPT_ID}@{prompt_version}"
    changed: dict[str, Any] = {}
    chosen = _chosen_authors(answer, offer)
    names: tuple[str, ...] = tuple(citation.authors.value or ())
    written = answer.quals
    if chosen is not None and citation.authors.verified and not citation.authors_are_organizations:
        places = None if chosen[1] else _places_in(chosen[0], names)
        if places is not None:
            chosen = names, False
            written = tuple(
                quals.model_copy(update={"author": places[quals.author - 1] + 1}) for quals in written
            )
    if (
        chosen is not None
        and chosen[0]
        and (chosen[0] != names or chosen[1] != citation.authors_are_organizations)
    ):
        names = chosen[0]
        if answer.author_candidate is not None:
            offered = offer.authors[answer.author_candidate - 1]
            raw = f"{tag}: author candidate {answer.author_candidate} ({offered.source.value}: {offered.raw})"
        else:
            raw = f"{tag}: {_regions_named(named.region for named in answer.author_names)}"
        changed["authors"] = CitationField[tuple[str, ...]](value=names, source=_MODEL, raw=raw)
        changed["authors_are_organizations"] = chosen[1]
        changed["author_credentials"] = CitationField[str]()
    if written:
        ordered = sorted(written, key=lambda quals: quals.author)
        text = (
            _one_line(ordered[0].quals)
            if len(names) == 1
            else "; ".join(
                f"{natural_order(names[quals.author - 1])}, {_one_line(quals.quals)}" for quals in ordered
            )
        )
        cited = (region for quals in ordered for region in quals.regions)
        changed["author_credentials"] = CitationField[str](
            value=text,
            source=_MODEL,
            raw=f"{tag}: quals from {_regions_named(cited)}{_pages(written, offer)}",
        )
    if answer.date_candidate is not None:
        offered_date = offer.dates[answer.date_candidate - 1]
        if (
            offered_date.moment != citation.published_at.value
            or offered_date.precision is not citation.published_at_precision
        ):
            changed["published_at"] = CitationField[datetime](
                value=_stated_moment(offered_date),
                source=_MODEL,
                raw=(
                    f"{tag}: date candidate {answer.date_candidate} "
                    f"({offered_date.source.value}: {offered_date.raw})"
                ),
            )
            changed["published_at_precision"] = offered_date.precision
    if (
        "author_credentials" in changed
        and "authors" not in changed
        and changed["author_credentials"] == citation.author_credentials
    ):
        del changed["author_credentials"]
    fields = tuple(name for name in _FIELD_ORDER if name in changed)
    if not fields:
        return citation, ()
    return citation.evolve(**changed), fields


_FIELD_ORDER: Final = ("authors", "author_credentials", "published_at")


def _pages(written: Sequence[AuthorQuals], offer: CiteOffer) -> str:
    """The pages beyond the source the quals were read on, for the cite's own record of where."""
    numbers = sorted({number for quals in written for number in quals.regions})
    pages = dict.fromkeys(page for number in numbers if (page := offer.regions[number - 1].page) is not None)
    return f" of {', '.join(pages)}" if pages else ""


def _regions_named(numbers: Any) -> str:
    distinct = sorted(set(numbers))
    return f"region {distinct[0]}" if len(distinct) == 1 else f"regions {', '.join(map(str, distinct))}"


def _stated_moment(offered: DateOffer) -> datetime:
    """A chosen date at the start of the day, month or year its source stated, in UTC: the day the raw
    text names, not the UTC day of the instant, which a late-evening time west of UTC moves on."""
    stated = parse_stated_date(offered.raw)
    day = (
        stated.calendar_date
        if stated is not None and stated.moment == offered.moment
        else offered.moment.astimezone(UTC).date()
    )
    if offered.precision is DatePrecision.DAY:
        return datetime(day.year, day.month, day.day, tzinfo=UTC)
    return offered.moment


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _listed_authors(offer: CiteOffer) -> str:
    lines = [
        f"{number}. {'; '.join(author.names)} ({'organization; ' if author.organizations else ''}"
        f"{author.source.value})"
        for number, author in enumerate(offer.authors, start=1)
    ]
    return "\n".join(lines) or _NONE_LISTED


def _listed_dates(offer: CiteOffer) -> str:
    lines: list[str] = []
    for number, offered in enumerate(offer.dates, start=1):
        moment = _stated_moment(offered)
        shown = {
            DatePrecision.DAY: f"{moment:%Y-%m-%d}",
            DatePrecision.MONTH: f"{moment:%Y-%m}",
            DatePrecision.YEAR: f"{moment:%Y}",
        }[offered.precision]
        lines.append(f"{number}. {shown} ({offered.source.value})")
    return "\n".join(lines) or _NONE_LISTED


def _listed_regions(offer: CiteOffer) -> str:
    lines = [
        f"[{number}] {_label(region)}: {region.text}" for number, region in enumerate(offer.regions, start=1)
    ]
    return "\n".join(lines) or _NONE_LISTED


def _label(region: CiteRegion) -> str:
    about = region.kind.value if region.about is None else f"{region.kind.value} {region.about}"
    return about if region.page is None else f"{about}, from {region.page}"


class CiteChooser:
    """Asks `cite.choose` for a cite's choice; see the module docstring.

    Its prompt is looked up when it is built, so one that no prompt file registers stops the program at its
    start with a :class:`~debate_core.application.settings.ConfigurationError`.
    """

    def __init__(
        self, *, guard: StructuredOutputGuard | None, prompt_version: str = CITE_CHOOSE_PROMPT_VERSION
    ) -> None:
        if guard is not None:
            guard.prompts.get(CITE_CHOOSE_PROMPT_ID, prompt_version)
        self._guard = guard
        self._prompt_version = prompt_version

    @property
    def prompt_version(self) -> str:
        return self._prompt_version

    async def choose(
        self, citation: Citation, offer: CiteOffer, *, url: str, credentials_only: bool = False
    ) -> ChoiceOutcome:
        """`citation` after the model's choice, or as it was with a warning saying why.

        Nothing is asked when there is nothing to choose: no region to read, and at most one candidate
        for the author and one for the date. With `credentials_only`, what is asked is the same, and only
        the credentials of `citation`'s own authors are taken from the answer.
        """
        if not offer.regions and len(offer.authors) <= 1 and len(offer.dates) <= 1:
            return ChoiceOutcome(citation=citation)
        if self._guard is None:
            return ChoiceOutcome(
                citation=citation, warning=f"{CITE_CHOOSE_PROMPT_ID} is not configured; {_FELL_OPEN}"
            )
        prompt = ModelPrompt(
            prompt_id=CITE_CHOOSE_PROMPT_ID,
            prompt_version=self._prompt_version,
            variables={
                "url": url,
                "authors": _listed_authors(offer),
                "dates": _listed_dates(offer),
                "regions": _listed_regions(offer),
                "max_quals_words": MAX_QUALS_WORDS,
                "max_authors_with_quals": MAX_AUTHORS_WITH_QUALS,
            },
        )
        try:
            result = await self._guard.generate(
                CITE_CHOOSE_TASK_CLASS,
                prompt,
                CiteChoice,
                policy=CITE_CHOOSE_POLICY,
                attempt_check=lambda answer, attempt: [
                    problem
                    for problem in choice_problems(answer, offer)
                    if attempt == 1 or problem.loc[0] != "quals"
                ],
            )
        except ModelOutputError as refused:
            return _fell_open(citation, "the model's choice did not validate after one repair", refused)
        except (BudgetExceededError, UnpricedModelError) as refused:
            return _fell_open(citation, "the budget guard refused the choice", refused)
        except DomainError as unavailable:
            return _fell_open(citation, "the model could not be asked", unavailable)
        answer = _without_refused_quals(result.output, offer)
        if credentials_only:
            answer = _without_refused_quals(_credentials_alone(answer, offer), offer)
        answer = _with_past_roles_marked(answer, offer, citation.publication.value)
        chosen, fields = apply_choice(citation, answer, offer, prompt_version=self._prompt_version)
        return ChoiceOutcome(
            citation=chosen, fields=fields, model=result.metadata, quals=_written(answer, offer)
        )


def _fell_open(citation: Citation, reason: str, error: BaseException) -> ChoiceOutcome:
    code = error_code_of(error)
    logger.warning("cite.choose fell open; the cite keeps its harvested values", extra={"error_code": code})
    return ChoiceOutcome(citation=citation, warning=f"{reason}; {_FELL_OPEN} ({code})", code=code)


def _promoted_version() -> str | None:
    """The promoted version, or None when none is. A type checker reads the constant as its value alone,
    and would call the case of no pin impossible, which taking the pin out again brings back."""
    return PROMOTED_CITE_CHOOSE_VERSION


def cite_chooser(guard: StructuredOutputGuard, *, configured: str | None = None) -> CiteChooser | None:
    """The step a cut asks for its cite (`v1-e09-t20`), or None: every cite is then the harvested one.

    The version is `configured`, dev's `models.cite_choose_version`, a draft included, when it is set, and
    otherwise :data:`PROMOTED_CITE_CHOOSE_VERSION`. One no prompt file registers is refused here with
    :class:`~debate_core.application.settings.ConfigurationError`, before anything is fetched or asked.
    """
    version = configured if configured is not None else _promoted_version()
    if version is None:
        return None
    try:
        return CiteChooser(guard=guard, prompt_version=version)
    except ConfigurationError as error:
        setting = "models.cite_choose_version"
        named_by = setting if configured is not None else "config/promoted.yaml"
        raise ConfigurationError(
            f"invalid configuration: {named_by} names {CITE_CHOOSE_PROMPT_ID}@{version}, "
            f"which no prompt file registers: {error}",
            field=setting if configured is not None else None,
        ) from error
