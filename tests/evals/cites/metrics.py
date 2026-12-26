"""How close a cite is to the gold, field by field (v1-e09-t20, the PM's ruling of 2026-12-15, Q3).

Every score is per card and per field, in [0, 1]. Text is compared in one **folded** form
(:func:`fold`): HTML entities read, accents dropped, case folded, and every run of anything but a
letter or digit made one space. So quotes, dashes, "&#8217;" and "+" never decide a match.

* **Author**: F1 over the authors' surnames (:func:`author_score`). A surname is a name's last word,
  or with "Last, First" the word before the comma; a suffix such as "Jr." or "PhD" is not one. So name
  order, initials and a title such as "Ambassador" do not matter. An organization matches when its
  folded words overlap the gold's, or an alias's, at :data:`ORGANIZATION_F1` or more. Beside it, whether
  the first author is right: the short cite's name.
* **Date**: 1, 0.5 or 0 at the gold's precision (:func:`date_score`), on the day the cite prints
  (`stated_day`), never the UTC instant. 1 when it agrees at the gold's precision (a finer date that
  agrees counts in full); 0.5 when the year is right and the month or day is wrong or missing; 0 for
  the wrong year or no date.
* **Title**: token F1 over the folded words (:func:`title_score`), and whether they are equal.
* **Publication**: 1 when the folded value, a leading "the" dropped, equals the gold or one of its
  aliases; else 0 (:func:`publication_score`).
* **Quals**: the share of the gold's key phrases found in the cite's quals, a phrase found when any of
  its wordings is a run of whole folded words in them (:func:`quals_score`). None when the gold has no
  quals: such a card is left out of the quals mean. Their length is a diagnostic, never a penalty.

A card's **cite score** is the mean of its field scores, quals only where the gold has them; the
corpus's is the mean of the five field means (:func:`corpus_cite_score`).

**Integrity counts** (:func:`integrity`), which must be 0 on every card: a field a model chose or wrote
shown as verified, and a model's field whose `raw` does not name the prompt it came from.
"""

from __future__ import annotations

import html
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from statistics import fmean
from typing import Any, Final

from tests.evals.cites.gold import CiteGold

from debate_core.application.citation_service import stated_day
from debate_core.domain import Citation
from debate_core.domain.citation import CITATION_FIELD_NAMES
from debate_core.domain.enums import CitationFieldSource, DatePrecision

__all__ = [
    "FIELDS",
    "MODEL_RAW_PREFIX",
    "ORGANIZATION_F1",
    "CardScores",
    "Integrity",
    "author_score",
    "corpus_cite_score",
    "date_score",
    "fold",
    "integrity",
    "quals_unstated",
    "publication_score",
    "quals_score",
    "score_card",
    "surname",
    "title_score",
    "token_f1",
]

FIELDS: Final = ("author", "date", "title", "publication", "quals")
"""The five scored fields, in cite order."""
ORGANIZATION_F1: Final = 0.8
MODEL_RAW_PREFIX: Final = "cite.choose@"
"""How a field a model chose or wrote names its prompt in `raw`."""
_SUFFIXES: Final = frozenset({"jr", "sr", "ii", "iii", "iv", "phd", "md"})
_PRECISION_PARTS: Final = {DatePrecision.YEAR: 1, DatePrecision.MONTH: 2, DatePrecision.DAY: 3}


def fold(text: str) -> str:
    """`text` in the one form every comparison uses; see the module docstring."""
    decomposed = unicodedata.normalize("NFKD", html.unescape(text))
    bare = "".join(character for character in decomposed if not unicodedata.combining(character)).casefold()
    return " ".join("".join(c if c.isascii() and c.isalnum() else " " for c in bare).split())


def token_f1(gold: Sequence[str], got: Sequence[str]) -> float:
    """F1 of two word lists, each word counted as often as it occurs; 0 when either is empty."""
    common = sum((Counter(gold) & Counter(got)).values())
    if not gold or not got or not common:
        return 0.0
    precision, recall = common / len(got), common / len(gold)
    return 2 * precision * recall / (precision + recall)


def surname(name: str) -> str:
    """A person's surname, folded: "Garard" for "Olivia A. Garard" and for "Garard, Olivia"."""
    parts = [part for part in name.split(",") if part.strip()]
    if len(parts) > 1 and not all(set(fold(part).split()) <= _SUFFIXES for part in parts[1:]):
        words = fold(parts[0]).split()
    else:
        words = [word for word in fold(name).split() if word not in _SUFFIXES]
    return words[-1] if words else ""


def author_score(gold: CiteGold, authors: Sequence[str] | None) -> tuple[float, bool]:
    """The authors' F1 against the gold, and whether the first author is right."""
    if not authors:
        return 0.0, False
    if gold.organization:
        names = (*gold.authors, *gold.author_aliases)
        matches = [
            any(token_f1(fold(name).split(), fold(author).split()) >= ORGANIZATION_F1 for name in names)
            for author in authors
        ]
        return (1.0 if any(matches) else 0.0), matches[0]
    expected = [surname(name) for name in gold.authors]
    got = [surname(name) for name in authors]
    return token_f1(expected, got), got[0] == expected[0]


def date_score(gold: str, day: date | None, precision: DatePrecision) -> float:
    """1, 0.5 or 0: the printed `day`, known to `precision`, against the gold's date."""
    if day is None:
        return 0.0
    expected = [int(part) for part in gold.split("-")]
    got = [day.year, day.month, day.day][: _PRECISION_PARTS[precision]]
    if got[0] != expected[0]:
        return 0.0
    if len(got) < len(expected):
        return 0.5
    return 1.0 if got[: len(expected)] == expected else 0.5


def title_score(gold: str, title: str | None) -> tuple[float, bool]:
    """The title's token F1 against the gold, and whether the two are equal once folded."""
    if title is None:
        return 0.0, False
    return token_f1(fold(gold).split(), fold(title).split()), fold(gold) == fold(title)


def _without_article(text: str) -> str:
    folded = fold(text)
    return folded[4:] if folded.startswith("the ") else folded


def publication_score(names: Sequence[str], publication: str | None) -> float:
    """1 when `publication` is one of the gold's names, a leading "the" aside; else 0."""
    if publication is None or not _without_article(publication):
        return 0.0
    return 1.0 if _without_article(publication) in {_without_article(name) for name in names} else 0.0


def quals_score(keys: Sequence[Sequence[str]], quals: str | None) -> float | None:
    """The share of `keys` found in `quals`; None when the gold has no quals."""
    if not keys:
        return None
    if not quals:
        return 0.0
    padded = f" {fold(quals)} "
    found = [any(f" {fold(wording)} " in padded for wording in key) for key in keys]
    return sum(found) / len(keys)


@dataclass(frozen=True)
class Integrity:
    """Counts that must be 0 on every card (the module docstring)."""

    model_verified: int = 0
    """Fields a model chose or wrote that are shown as verified."""
    model_unnamed: int = 0
    """Fields a model chose or wrote whose `raw` does not name the prompt they came from."""
    quals_unstated: int = 0
    """Quals a model wrote with a word the page they name does not state (`v1-e09-t42`)."""

    def as_json(self) -> dict[str, int]:
        return {
            "model_verified": self.model_verified,
            "model_unnamed": self.model_unnamed,
            "quals_unstated": self.quals_unstated,
        }


def _fields(citation: Citation) -> list[Any]:
    return [getattr(citation, name) for name in CITATION_FIELD_NAMES]


def quals_unstated(quals: str, named_page: str) -> tuple[str, ...]:
    """The words of `quals` that `named_page`, the text of the page they were read from, does not hold.

    On purpose not the product's own check: it reads the page's words, not the regions the model was
    shown, and allows a word only its ending ("reporter" where the page says "reported") and "former".
    """
    page = set(fold(named_page).split())
    openings = {word[:size] for word in page for size in (4, 5)}
    return tuple(
        word
        for word in fold(quals).split()
        if len(word) > 3
        and word not in page
        and word[: min(5, len(word) - 2)] not in openings
        and word not in ("former", "with", "from")
    )


def integrity(citation: Citation, named_page: str | None = None) -> Integrity:
    """`citation`'s integrity counts; `named_page` is the text its quals say they were read from."""
    by_model = [field for field in _fields(citation) if field.source is CitationFieldSource.MODEL]
    return Integrity(
        model_verified=sum(1 for field in by_model if field.verified),
        model_unnamed=sum(1 for field in by_model if not (field.raw or "").startswith(MODEL_RAW_PREFIX)),
        quals_unstated=int(
            named_page is not None
            and citation.author_credentials.source is CitationFieldSource.MODEL
            and bool(quals_unstated(citation.author_credentials.value or "", named_page))
        ),
    )


@dataclass(frozen=True)
class CardScores:
    """One card's scores and diagnostics, against its gold."""

    author: float
    first_author: bool
    date: float
    title: float
    title_exact: bool
    publication: float
    quals: float | None
    quals_present: bool
    quals_words: int | None
    integrity: Integrity

    @property
    def cite_score(self) -> float:
        """The mean of this card's field scores, quals only where the gold has them."""
        scores = [self.author, self.date, self.title, self.publication]
        return fmean([*scores, self.quals] if self.quals is not None else scores)

    def as_json(self) -> dict[str, Any]:
        return {
            "author": self.author,
            "first_author": self.first_author,
            "date": self.date,
            "title": self.title,
            "title_exact": self.title_exact,
            "publication": self.publication,
            "quals": self.quals,
            "quals_present": self.quals_present,
            "quals_words": self.quals_words,
            "cite_score": self.cite_score,
            "integrity": self.integrity.as_json(),
        }


def score_card(gold: CiteGold, citation: Citation, *, named_page: str | None = None) -> CardScores:
    """`citation` scored against `gold`; `named_page` as :func:`integrity` takes it."""
    author, first = author_score(gold, citation.authors.value)
    title, exact = title_score(gold.title, citation.title.value)
    quals = citation.author_credentials.value
    return CardScores(
        author=author,
        first_author=first,
        date=date_score(gold.date, stated_day(citation.published_at), citation.published_at_precision),
        title=title,
        title_exact=exact,
        publication=publication_score(gold.publication, citation.publication.value),
        quals=quals_score(gold.quals_keys, quals),
        quals_present=bool(quals),
        quals_words=len(fold(quals).split()) if quals else None,
        integrity=integrity(citation, named_page),
    )


def corpus_cite_score(field_means: Mapping[str, float | None]) -> float:
    """The corpus's cite score: the mean of the five field means (a field no card has is left out)."""
    return fmean(value for name in FIELDS if (value := field_means.get(name)) is not None)
