"""The card types a debater cuts for, as `card.select` is told them (v1-e09-t17).

A card's type is what the card does in the argument it is cut for: the research's six types, as
v1-e09-t15 labels the golden corpus with them. `card.select` from
:data:`~debate_core.application.card_selection.CARD_TYPE_FROM_VERSION` on reads one, and its
template holds the coach-approved guidance for each tested type. The type is always given, never
guessed: by the coach's label in the oracle experiment, and once wired by what the debater already
says (`--need`'s taxonomy need, `--argument`'s family).

Kritik is a type a debater can name, but no golden card tests its guidance yet (the PM's ruling Q12 A
of 2026-12-15), so the template renders nothing for it, exactly as it renders no type.
"""

from __future__ import annotations

from enum import StrEnum

__all__ = ["CardType"]


class CardType(StrEnum):
    """One card type; its value is the id `--need` and the card types file use."""

    UNIQUENESS = "uniqueness"
    LINK = "link"
    INTERNAL_LINK = "internal-link"
    IMPACT = "impact"
    ANSWERS = "answers"
    KRITIK = "kritik"
