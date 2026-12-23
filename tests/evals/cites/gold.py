"""The cite gold: what each golden card's cite should say, written by hand (v1-e09-t20).

`cite_gold.json` holds one entry per golden case, written by the session from the case's team cite
(`expected.json`'s `full_cite`), never from the pipeline, and confirmed by the coach (the PM's rulings
of 2026-12-15, Q2; the coach's C5). Each entry gives:

* `authors`, in order, and `organization` when they name an organization, with `author_aliases`
  for the other names an organization goes by;
* `date` as `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, at the precision a coach prints;
* `title`;
* `publication`: every name the publication may go by, the first the one a coach prints;
* `quals_keys`: the phrases good quals hold (a role, an institution), each as the wordings it may take;
  an empty list when the team wrote no quals;
* `note`, where the team cite did not settle a field, and `confirmed`.

**The cite set stays on version 1 of the golden set** (:data:`CITE_GOLDEN_VERSION`; the PM's ruling Q9 A of
2026-12-22, v1-e09-t37). A cite score reads the article's page and this file, and four of version 2's five
repairs change neither; `ld-011` was retired for its card, not its page. So the cases are read from the
frozen version 1, and new cite reports stay comparable with the committed ones.

A team cite's cutter mark is never copied here. The file sits beside the card-span eval's
`split.json` and `card_types.json` and works the same way: it names exactly the corpus's cases
(:func:`check_covers`), and the two cases of one card carry the same entry (:func:`check_cards`).
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Final

__all__ = [
    "CITE_GOLDEN_VERSION",
    "GOLD_FILE",
    "GOLD_FORMAT",
    "CiteGold",
    "CiteGoldError",
    "check_cards",
    "check_covers",
    "read_gold",
]

GOLD_FILE: Final = Path(__file__).resolve().parent / "cite_gold.json"
GOLD_FORMAT: Final = "cite-gold/1"
CITE_GOLDEN_VERSION: Final = 1
"""The version of the golden set whose cases the gold names (`card_spans/golden_set.py`)."""
_DATE: Final = re.compile(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?")
_KEYS: Final = frozenset(
    {
        "authors",
        "organization",
        "author_aliases",
        "date",
        "title",
        "publication",
        "quals_keys",
        "note",
        "confirmed",
    }
)


class CiteGoldError(ValueError):
    """The gold file is malformed, or does not match the corpus."""


@dataclass(frozen=True)
class CiteGold:
    """One case's gold cite."""

    case_id: str
    authors: tuple[str, ...]
    date: str
    title: str
    publication: tuple[str, ...]
    quals_keys: tuple[tuple[str, ...], ...]
    organization: bool = False
    author_aliases: tuple[str, ...] = ()
    note: str | None = None
    confirmed: bool = False

    @property
    def scored_fields(self) -> tuple[Any, ...]:
        """Everything that is scored, so two cases of one card can be compared."""
        return (
            self.authors,
            self.organization,
            self.author_aliases,
            self.date,
            self.title,
            self.publication,
            self.quals_keys,
        )


def _texts(case_id: str, name: str, value: object, *, empty: bool = False) -> tuple[str, ...]:
    if not isinstance(value, list) or (not value and not empty):
        raise CiteGoldError(f"{case_id}: {name} must be a{'' if empty else ' non-empty'} list of text")
    texts = tuple(value)
    if not all(isinstance(text, str) and text.strip() for text in texts):
        raise CiteGoldError(f"{case_id}: every {name} entry must be non-empty text")
    return texts  # pyright: ignore[reportReturnType]


def _date(case_id: str, value: object) -> str:
    if not isinstance(value, str) or (match := _DATE.fullmatch(value)) is None:
        raise CiteGoldError(f"{case_id}: date must be YYYY, YYYY-MM or YYYY-MM-DD, not {value!r}")
    year, month, day = int(match[1]), int(match[2] or 1), int(match[3] or 1)
    try:
        date(year, month, day)
    except ValueError as error:
        raise CiteGoldError(f"{case_id}: date {value!r} is not a calendar date") from error
    return value


def _entry(case_id: str, value: object) -> CiteGold:
    if not isinstance(value, dict):
        raise CiteGoldError(f"{case_id}: an entry must be an object")
    entry: dict[str, Any] = value  # pyright: ignore[reportUnknownVariableType]
    unknown = sorted(set(entry) - _KEYS)
    if unknown:
        raise CiteGoldError(f"{case_id}: unknown keys {', '.join(unknown)}")
    title = entry.get("title")
    if not isinstance(title, str) or not title.strip():
        raise CiteGoldError(f"{case_id}: title must be non-empty text")
    keys = entry.get("quals_keys")
    if not isinstance(keys, list):
        raise CiteGoldError(f"{case_id}: quals_keys must be a list of wordings lists")
    quals_keys = tuple(_texts(case_id, "quals_keys wording", key) for key in keys)  # pyright: ignore[reportUnknownVariableType]
    organization = entry.get("organization", False)
    confirmed = entry.get("confirmed", False)
    note = entry.get("note")
    if not isinstance(organization, bool) or not isinstance(confirmed, bool):
        raise CiteGoldError(f"{case_id}: organization and confirmed must be true or false")
    if note is not None and not isinstance(note, str):
        raise CiteGoldError(f"{case_id}: note must be text")
    aliases = _texts(case_id, "author_aliases", entry.get("author_aliases", []), empty=True)
    if aliases and not organization:
        raise CiteGoldError(f"{case_id}: only an organization author has aliases")
    return CiteGold(
        case_id=case_id,
        authors=_texts(case_id, "authors", entry.get("authors")),
        date=_date(case_id, entry.get("date")),
        title=title,
        publication=_texts(case_id, "publication", entry.get("publication")),
        quals_keys=quals_keys,
        organization=organization,
        author_aliases=aliases,
        note=note,
        confirmed=confirmed,
    )


def read_gold(path: Path = GOLD_FILE) -> dict[str, CiteGold]:
    """Every case's gold cite, by case ID; :class:`CiteGoldError` when the file is malformed."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("format") != GOLD_FORMAT:  # pyright: ignore[reportUnknownMemberType]
        raise CiteGoldError(f"{path} is not a {GOLD_FORMAT} file")
    cases = document.get("cases")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    if not isinstance(cases, dict):
        raise CiteGoldError(f"{path}: cases must be an object")
    return {str(case_id): _entry(str(case_id), value) for case_id, value in cases.items()}  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]


def check_covers(gold: Mapping[str, CiteGold], case_ids: Sequence[str]) -> None:
    """:class:`CiteGoldError` unless `gold` names exactly `case_ids`."""
    missing, extra = sorted(set(case_ids) - set(gold)), sorted(set(gold) - set(case_ids))
    if missing or extra:
        raise CiteGoldError(
            "the gold does not match the corpus: "
            + "; ".join(
                part
                for part in (
                    f"missing {', '.join(missing)}" if missing else "",
                    f"not in the corpus {', '.join(extra)}" if extra else "",
                )
                if part
            )
        )


def check_cards(gold: Mapping[str, CiteGold], cards: Sequence[Sequence[str]]) -> None:
    """:class:`CiteGoldError` when the cases of one card do not carry the same scored entry."""
    for case_ids in cards:
        entries = {gold[case_id].scored_fields for case_id in case_ids}
        if len(entries) > 1:
            raise CiteGoldError(f"the cases of one card differ in their gold: {', '.join(case_ids)}")
