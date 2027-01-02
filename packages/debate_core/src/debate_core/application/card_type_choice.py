"""The card type a cut is cut for, from what the debater gives: never guessed (v1-e09-t17).

card.select 1.4.0 gives the coach's cutting guidance for the card's type, and the type comes from the
debater, never from the model (the spec forbids the model guessing it). The PM's ruling Q19 A of
2026-12-17 says where:

* `search --auto-cut` (:func:`search_card_type`): `--argument` and `--need` are the taxonomy's ids. An
  argument of the kritik family gives kritik, whatever the need. Otherwise a need with a card type's name
  gives that type, answers in any family. Any other need, a framing, theory or counterplan one, gives none.
* `cut` (:func:`cut_card_type`): `--need` is free text and gives none. `--type` gives the type, and an
  `--argument` the taxonomy resolves to a kritik-family argument, by id or alias, gives kritik. A `--type`
  that contradicts a kritik `--argument` is refused rather than either being chosen.
* A find's reading (:func:`find_card_type`, v1-e43-t09): the same rule as a search's, for the argument and
  need the model read in the sentence, and none when it read none. So far only the count of the find test set
  asks it (`scripts/find_test_set.py count-card-types`): `find` itself still cuts untyped.
* `daily --auto-cut` stays untyped: its digest's needs come from
  :func:`~debate_core.application.batch_cut_service.batch_need`, which gives no type.

A type reaches card.select only when a typed version is promoted (v1-e09-t34) or dev's
`models.card_select_typed_version` names one (Q18 A), and that version guides the type: see
:class:`~debate_core.application.card_selection.CardSelector`.
"""

from __future__ import annotations

from debate_core.domain.argument_taxonomy import Argument, ArgumentKind, ArgumentTaxonomy
from debate_core.domain.search import SearchExpansion
from debate_core.evidence.card_types import CardType

__all__ = ["CardTypeContradiction", "cut_card_type", "find_card_type", "search_card_type"]

_NEED_CARD_TYPES: dict[str, CardType] = {
    card_type.value: card_type for card_type in CardType if card_type is not CardType.KRITIK
}
"""The needs named for a card type, by need id: `uniqueness`, `link`, `internal-link`, `impact`, `answers`."""


class CardTypeContradiction(ValueError):
    """`cut --type` names a type that a kritik `--argument` contradicts: a usage error, refused before
    anything is fetched or asked."""

    def __init__(self, given: CardType, argument: Argument) -> None:
        self.given = given
        """The type `--type` named."""
        self.argument_id = argument.id
        """The kritik argument `--argument` resolved to."""
        super().__init__(
            f"--type {given.value} contradicts --argument {argument.id}, a kritik: its cards are cut as "
            f"{CardType.KRITIK.value}. Leave out --type, or give --type {CardType.KRITIK.value}"
        )


def search_card_type(taxonomy: ArgumentTaxonomy, expansion: SearchExpansion) -> CardType | None:
    """The type `search --auto-cut` cuts every card for: kritik for a kritik-family argument, else the
    type its need is named for, else None."""
    return _card_type_of(taxonomy, expansion.argument, expansion.need)


def find_card_type(taxonomy: ArgumentTaxonomy, argument: str | None, need: str | None) -> CardType | None:
    """The type a find's reading gives: :func:`search_card_type`'s for the same argument and need, and None
    when either is missing, as when the reading fell open or named no argument."""
    if argument is None or need is None:
        return None
    return _card_type_of(taxonomy, argument, need)


def cut_card_type(
    taxonomy: ArgumentTaxonomy, argument: str | None, given: CardType | None
) -> CardType | None:
    """The type `cut` cuts its card for: kritik when `argument` is a kritik-family argument, else `given`.

    Raises :class:`CardTypeContradiction` when `given` is another type and `argument` is a kritik.
    """
    found = None if argument is None else taxonomy.find_argument(argument)
    if found is None or not _is_kritik(found):
        return given
    if given is not None and given is not CardType.KRITIK:
        raise CardTypeContradiction(given, found)
    return CardType.KRITIK


def _card_type_of(taxonomy: ArgumentTaxonomy, argument: str, need: str) -> CardType | None:
    found = taxonomy.find_argument(argument)
    if found is not None and _is_kritik(found):
        return CardType.KRITIK
    return _NEED_CARD_TYPES.get(need)


def _is_kritik(argument: Argument) -> bool:
    return argument.kind is ArgumentKind.KRITIK
