"""Each golden case's card type, and how it is read (v1-e09-t15).

`card_types.json` beside this file gives every case one card type: what the card does in the
argument its tag belongs to. The six types are the card-cutting accuracy research's: uniqueness,
link, internal-link, impact, answers and kritik. The session proposed each case's type from its tag
and research need; a type is the coach's only once its `confirmed` is true, and a breakdown by type
says how many of its cases are still proposals.

The file sits beside `split.json` rather than in each case's `case.json`, so no golden fixture
changes: like the split, it must name exactly the corpus's cases, and a case added later is added to
it by hand. A duplicate pair is one card and must carry one type.

The model's own guess at a card's role, `argument_role` in its `card.select` answer, has four values,
the first four types: :data:`ROLE_OF_TYPE` maps a type to the role that names it. Answers and kritik
have no role, so the model cannot name them, and an agreement score counts them apart.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

__all__ = [
    "CARD_TYPES",
    "CARD_TYPES_FILE",
    "ROLE_OF_TYPE",
    "CardType",
    "CardTypeError",
    "check_covers",
    "read_card_types",
    "type_of_card",
]

CARD_TYPES_FILE: Final = Path(__file__).resolve().parent / "card_types.json"
CARD_TYPES_FORMAT: Final = "card-span-card-types/1"
CARD_TYPES: Final = ("uniqueness", "link", "internal-link", "impact", "answers", "kritik")
"""The research's six card types, in the order a breakdown lists them."""
ROLE_OF_TYPE: Final = {
    "uniqueness": "uniqueness",
    "link": "link",
    "internal-link": "internal_link",
    "impact": "impact",
}
"""The `argument_role` that names each type the model can name; answers and kritik have none."""


class CardTypeError(ValueError):
    """The card types file is unreadable, does not cover the corpus exactly, or splits a duplicate pair."""


@dataclass(frozen=True)
class CardType:
    """One case's card type, and whether the coach has confirmed it."""

    card_type: str
    confirmed: bool


def _entry(case_id: str, value: object, path: Path) -> CardType:
    if not isinstance(value, dict):
        raise CardTypeError(f"the card types file {path} gives {case_id} no card_type and confirmed")
    card_type, confirmed = value.get("card_type"), value.get("confirmed")
    if card_type not in CARD_TYPES:
        raise CardTypeError(
            f"the card types file {path} gives {case_id} the type {card_type!r}, not one of "
            + ", ".join(CARD_TYPES)
        )
    if not isinstance(confirmed, bool):
        raise CardTypeError(f"the card types file {path} gives {case_id} no true or false confirmed")
    return CardType(card_type, confirmed)


def read_card_types(path: Path = CARD_TYPES_FILE) -> dict[str, CardType]:
    """`path`'s types, case ID to :class:`CardType`; :class:`CardTypeError` when it is not one."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CardTypeError(f"the card types file {path} cannot be read: {error}") from error
    cases = document.get("cases") if isinstance(document, dict) else None
    if (
        not isinstance(document, dict)
        or document.get("format") != CARD_TYPES_FORMAT
        or not isinstance(cases, dict)
    ):
        raise CardTypeError(f"the card types file {path} is not a {CARD_TYPES_FORMAT} file")
    return {case_id: _entry(case_id, value, path) for case_id, value in cases.items()}


def check_covers(types: Mapping[str, CardType], case_ids: Sequence[str]) -> None:
    """Raise :class:`CardTypeError` unless `types` names exactly the corpus's cases."""
    untyped = sorted(set(case_ids) - set(types))
    unknown = sorted(set(types) - set(case_ids))
    if untyped:
        raise CardTypeError(f"the card types file gives no type to {', '.join(untyped)}: add each by hand")
    if unknown:
        raise CardTypeError(f"the card types file names {', '.join(unknown)}, which the corpus does not hold")


def type_of_card(case_ids: Sequence[str], types: Mapping[str, CardType]) -> CardType:
    """The type of the card `case_ids` are: every case of a duplicate pair must carry the same one.

    The card's type counts as confirmed only when every one of its cases' is.
    """
    missing = [case_id for case_id in case_ids if case_id not in types]
    if missing:
        raise CardTypeError(f"the card types file gives no type to {', '.join(missing)}")
    kinds = {types[case_id].card_type for case_id in case_ids}
    if len(kinds) != 1:
        raise CardTypeError(f"{', '.join(case_ids)} are one card but carry different types")
    return CardType(kinds.pop(), all(types[case_id].confirmed for case_id in case_ids))
