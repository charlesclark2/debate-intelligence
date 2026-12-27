"""What is said beside a cut card, in one place for every command that cuts one (`v1-e09-t57`).

`cut`, `search --auto-cut`, `daily --auto-cut` and `find` all hold the same
:class:`~debate_core.application.card_types.CutResult`. :func:`card_notes` puts what it says about the
card into words, and :func:`card_note_fields` into JSON, so no command has a wording of its own. `cut`
says them all; the commands that cut several cards say the warnings (:func:`card_warnings`,
:func:`card_warning_fields`). A note changes no status, no exit code and no place in a ranking, and is
never in the document or its manifest:

* **Less than was asked for** (`v1-e09-t60`, `need_support`): the model that chose the evidence said that it
  proves only part of the need, or is only near it, so the note puts the need beside the tag. It is the
  model's opinion. The JSON has only which of the two it was, never the need or the tag.
* **A long cut** (`v1-e09-t43`, `v1-e09-t57`): past :data:`LONG_CARD_WORDS` words the note says how many the
  card has (`card_words`), for a person to choose a shorter cut. A card leaves nothing out between its first
  and last words, so what lay between the passages the model chose is in it, and the note says how many
  characters that is (`characters_joined`): beside the words when passages were joined with any word between
  them, and alone past :data:`MANY_CHARACTERS_JOINED`. It is one note either way, and never a limit.
* **Every word underlined** (`v1-e09-t58`, `every_word_underlined`): nobody can read that aloud as a card,
  so a person has to choose. The card is delivered whole.
* **More authors than credentials are looked for** (`v1-e09-t59`, `credentials_limit`): with more than
  three, how many there are, and that only the first three were looked for. It is information, not a
  warning.
* **An author with no credentials** (`v1-e09-t42`, `authors_without_credentials`): no page read for the
  cite states one, so the note names the author, for a person to look up.
* **Text the card leaves out** (`v1-e09-t44`, `passage_check`): the article's page shows text between the
  card's first and last words that the card lacks, or nobody could tell. The words quote the start of that
  text, so a person can find the place; the JSON has kinds and counts only.
* **Perhaps only an abstract** (`v1-e09-t70`, `may_be_only_an_abstract`): the article's page has the whole
  article in a PDF, and the text the card was cut from is as short as an abstract. `cut` alone says it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from debate_cli.output import JsonValue
from debate_core.application.card_types import CutResult, NeedShortfall
from debate_core.application.cite_choice import MAX_AUTHORS_WITH_QUALS
from debate_core.evidence.selection_contract import NeedAlignment
from debate_core.retrieval.passage_check import MAY_BE_ONLY_AN_ABSTRACT, MissingText, PassageCheck, TextKind

__all__ = [
    "LONG_CARD_WORDS",
    "MANY_CHARACTERS_JOINED",
    "CardNote",
    "card_note_fields",
    "card_notes",
    "card_warning_fields",
    "card_warnings",
    "on_one_line",
]

LONG_CARD_WORDS: Final = 750
"""A card with more words than this is said to be long: the upper end of what `card.select` is told is
usual (v1-e09-t57, the PM's amendment of 2026-12-25)."""

MANY_CHARACTERS_JOINED: Final = 3000
"""More characters than this between the passages the model chose, and the card's note says how many it
kept, so a person can choose a shorter cut (v1-e09-t43, the PM's ruling of 2026-12-23)."""

_BETWEEN_WORDS: Final = re.compile(r"\s+|\u2014|--+")
"""What stands between two words a reader reads: a space, a line's end, an em dash, or one typed as "--"."""
_INFORMATION: Final = frozenset({"credentials_limit", "may_be_only_an_abstract"})
"""The fields of :func:`card_note_fields` that say something and warn of nothing."""

_NOT_IN_A_ROUND: Final = "Do not read this card in a round until you have checked it against the article."
_OPENING_WORDS: Final = 8
"""How many of a missing text's words a note shows, for a person to find its place on the page."""

_SIGNS: Final = {
    TextKind.FORMULA: ("formula", "formulas"),
    TextKind.RAISED_NUMBER: ("raised number", "raised numbers"),
}


@dataclass(frozen=True, slots=True)
class CardNote:
    """One thing said beside a card: a short label, and the words, as plain text."""

    label: str
    words: str
    is_warning: bool = True
    """False for information a person need not act on."""


def card_notes(result: CutResult) -> tuple[CardNote, ...]:
    """Everything `cut` says beside `result`'s card, in the order it says it."""
    notes: list[CardNote] = []
    if short := result.need_shortfall:
        notes.append(_need_note(short, result.card.tag))
    if long := _long_cut(result):
        notes.append(long)
    if result.every_word_underlined:
        notes.append(
            CardNote(
                "Underlining",
                "Every word of this card is underlined, so nothing on it says what to read. Choose what you "
                "will read, and take the underline off the rest, before you use the card in a round.",
            )
        )
    if authors := result.authors_past_the_credentials_limit:
        notes.append(
            CardNote(
                "Authors",
                f"{authors} authors. Credentials are looked for only for the first three.",
                is_warning=False,
            )
        )
    if result.authors_without_credentials:
        notes.append(CardNote("Credentials", _no_credentials(result.authors_without_credentials)))
    if check := _passage_warning(result):
        notes.append(_passage_note(check))
    if _may_be_only_an_abstract(result):
        notes.append(CardNote("Short text", MAY_BE_ONLY_AN_ABSTRACT, is_warning=False))
    return tuple(notes)


def card_note_fields(result: CutResult) -> dict[str, JsonValue]:
    """The same notes for a program, one key each: counts and names, never the article's words."""
    words, joined = _long_by(result)
    unnamed = result.authors_without_credentials
    authors = result.authors_past_the_credentials_limit
    short = result.need_shortfall
    return {
        **({"need_support": {"alignment": short.alignment.value}} if short else {}),
        **({"card_words": words} if words else {}),
        **({"characters_joined": joined} if joined else {}),
        **({"every_word_underlined": True} if result.every_word_underlined else {}),
        **({"authors_without_credentials": list(unnamed)} if unnamed else {}),
        **({"credentials_limit": {"authors": authors, "first": MAX_AUTHORS_WITH_QUALS}} if authors else {}),
        **({"passage_check": _counts(check)} if (check := _passage_warning(result)) else {}),
        **({"may_be_only_an_abstract": True} if _may_be_only_an_abstract(result) else {}),
    }


def on_one_line(text: str) -> str:
    """A page's text for a terminal: each character that cannot be printed is a space, and spaces are one."""
    return " ".join("".join(sign if sign.isprintable() else " " for sign in text).split())


def card_warnings(result: CutResult) -> tuple[CardNote, ...]:
    """The notes that ask a person to look at the card before a round."""
    return tuple(note for note in card_notes(result) if note.is_warning)


def card_warning_fields(result: CutResult) -> dict[str, JsonValue]:
    """:func:`card_note_fields`, for the warnings alone."""
    return {key: value for key, value in card_note_fields(result).items() if key not in _INFORMATION}


def _need_note(short: NeedShortfall, tag: str) -> CardNote:
    """That the card proves less than was asked for, with the need and the tag to compare."""
    says = (
        "This card proves only part of what you asked for."
        if short.alignment is NeedAlignment.PARTIAL
        else "This card is near what you asked for but does not prove it."
    )
    return CardNote(
        "Need",
        f"{says} You asked for: \u201c{on_one_line(short.need)}\u201d. "
        f"The card's tag: \u201c{on_one_line(tag)}\u201d.",
    )


def _words_read(body: str) -> int:
    """How many words of a card's body a person reads, underlined or not.

    A dash or an ellipsis standing alone is no word, "policy\u2014which" is two, and "well-known" is one.
    """
    return sum(1 for word in _BETWEEN_WORDS.split(body) if any(sign.isalnum() for sign in word))


def _long_by(result: CutResult) -> tuple[int, int]:
    """The card's words and the characters joining kept in it, each 0 when it is not worth saying."""
    words = _words_read(result.card.evidence_text)
    if words > LONG_CARD_WORDS:
        return words, result.characters_joined
    return 0, result.characters_joined if result.characters_joined > MANY_CHARACTERS_JOINED else 0


def _long_cut(result: CutResult) -> CardNote | None:
    """The one note about a long card, whatever made it long."""
    words, joined = _long_by(result)
    if words and result.joined_passages_touch:
        joined = 0
    said: list[str] = []
    if words:
        said.append(
            f"This card is {words} words long. A card usually runs to {LONG_CARD_WORDS} words at most, so a "
            "shorter cut may do."
        )
    if joined:
        said.append(
            f"{joined} characters lie between the passages the model chose, and the card quotes them: a card "
            "may leave nothing out between its first and last words."
        )
    if not said:
        return None
    said.append(
        "For a shorter card, run cut on this article with a narrower --need, or shorten this one from its "
        "start or its end."
    )
    return CardNote("Long cut", " ".join(said))


def _no_credentials(authors: Sequence[str]) -> str:
    """The sentence that says no credential was found, naming each author."""
    named = ", ".join(map(on_one_line, authors))
    return (
        f"none were found for {named}: no page read for this cite states one. Look them up before you read "
        "the card."
    )


def _may_be_only_an_abstract(result: CutResult) -> bool:
    return result.passage is not None and result.passage.may_be_only_an_abstract


def _passage_warning(result: CutResult) -> PassageCheck | None:
    """The passage check when it has something to say: text is missing, or it could not be told."""
    check = result.passage
    return check if check is not None and (check.missing or check.uncheckable is not None) else None


def _counts(check: PassageCheck) -> dict[str, JsonValue]:
    counts = check.counted()
    return {
        "missing": [
            {"kind": count.kind.value, "pieces": count.pieces, "characters": count.characters}
            for count in counts.missing
        ],
        "uncheckable": counts.uncheckable.value if counts.uncheckable is not None else None,
    }


def _passage_note(check: PassageCheck) -> CardNote:
    """What the card leaves out, or that nobody could tell, in words a coach reads."""
    if check.uncheckable is not None:
        return CardNote(
            "Not checked",
            f"This card could not be compared with its article: {check.uncheckable.in_words}. It may leave "
            f"out part of the article between its first and last words. {_NOT_IN_A_ROUND}",
        )
    said = [*_of_text_left_out(check), *_of_formulas(check), _NOT_IN_A_ROUND]
    return CardNote("Left out", " ".join(said))


def _of_text_left_out(check: PassageCheck) -> list[str]:
    missing = [stretch for stretch in check.missing if not stretch.kind.is_a_sign]
    if not missing:
        return []
    counts = [count for count in check.counted().missing if not count.kind.is_a_sign]
    kinds = ", ".join(f"{count.kind.in_words}: {count.characters}" for count in counts)
    unsure = all(count.kind is TextKind.UNCLEAR for count in counts)
    return [
        f"This card {'may leave' if unsure else 'leaves'} out part of the article between its first and last "
        f"words. The page has {len(missing)} {'piece' if len(missing) == 1 else 'pieces'} of text there that "
        f"the card lacks, {sum(count.characters for count in counts)} characters ({kinds}). The first starts "
        f"\u201c{_first_words(missing[0])}\u201d."
    ]


def _of_formulas(check: PassageCheck) -> list[str]:
    signs = [stretch for stretch in check.missing if stretch.kind.is_a_sign]
    if not signs:
        return []
    kinds = " and ".join(
        f"{count.pieces} {_SIGNS[count.kind][count.pieces != 1]}"
        for count in check.counted().missing
        if count.kind.is_a_sign
    )
    before = " ".join(on_one_line(signs[0].opening).split()[-_OPENING_WORDS:])
    return [
        f"The page has {kinds} inside this passage that the card leaves out or may show wrongly, such as 104 "
        f"for 10 to the 4th power. The first comes after \u201c{before}\u201d."
    ]


def _first_words(missing: MissingText) -> str:
    """The first few of a page's words, as plain text on one line."""
    words = on_one_line(missing.opening).split()
    whole = missing.characters <= len(missing.opening)
    # An opening shorter than its text may end inside a word.
    kept = words[:_OPENING_WORDS] if whole or len(words) == 1 else words[:-1][:_OPENING_WORDS]
    return " ".join(kept) + ("" if whole and len(kept) == len(words) else "\u2026")
