"""What is said beside a cut card, in one place for every command that cuts one (`v1-e09-t57`).

`cut`, `search --auto-cut`, `daily --auto-cut` and `find` all hold the same
:class:`~debate_core.application.card_types.CutResult`. :func:`card_notes` puts what it says about the
card into words, and :func:`card_note_fields` into JSON, so no command has a wording of its own. A note
changes no status, no exit code and no place in a ranking, and is never in the document or its manifest:

* **A long cut** (`v1-e09-t43`): a card leaves nothing out between its first and last words, so what lay
  between the passages the model chose is in it. Past :data:`MANY_CHARACTERS_JOINED` characters of that,
  the note says how many (`characters_joined`), for a person to choose a shorter cut.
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
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from debate_cli.output import JsonValue
from debate_core.application.card_types import CutResult
from debate_core.application.cite_choice import MAX_AUTHORS_WITH_QUALS
from debate_core.retrieval.passage_check import MissingText, PassageCheck, TextKind

__all__ = ["MANY_CHARACTERS_JOINED", "CardNote", "card_note_fields", "card_notes"]

MANY_CHARACTERS_JOINED: Final = 3000
"""More characters than this between the passages the model chose, and the card's note says how many it
kept, so a person can choose a shorter cut (v1-e09-t43, the PM's ruling of 2026-12-23)."""

_NOT_IN_A_ROUND: Final = "Do not read this card in a round until you have checked it against the article."
_OPENING_WORDS: Final = 8
"""How many of a missing text's words a note shows, for a person to find its place on the page."""


@dataclass(frozen=True, slots=True)
class CardNote:
    """One thing said beside a card: a short label, and the words, as plain text."""

    label: str
    words: str


def card_notes(result: CutResult) -> tuple[CardNote, ...]:
    """Everything `cut` says beside `result`'s card, in the order it says it."""
    notes: list[CardNote] = []
    if joined := _many_joined(result):
        notes.append(
            CardNote(
                "Long cut",
                f"{joined} characters lie between the passages the model chose, and the card quotes them: a "
                "card may leave nothing out between its first and last words. For a shorter card, cut again "
                "with a narrower --need, or shorten this one from its start or its end.",
            )
        )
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
            CardNote("Authors", f"{authors} authors. Credentials are looked for only for the first three.")
        )
    if result.authors_without_credentials:
        notes.append(CardNote("Credentials", _no_credentials(result.authors_without_credentials)))
    if check := _passage_warning(result):
        notes.append(_passage_note(check))
    return tuple(notes)


def card_note_fields(result: CutResult) -> dict[str, JsonValue]:
    """The same notes for a program, one key each: counts and names, never the article's words."""
    joined = _many_joined(result)
    unnamed = result.authors_without_credentials
    authors = result.authors_past_the_credentials_limit
    return {
        **({"characters_joined": joined} if joined else {}),
        **({"every_word_underlined": True} if result.every_word_underlined else {}),
        **({"authors_without_credentials": list(unnamed)} if unnamed else {}),
        **({"credentials_limit": {"authors": authors, "first": MAX_AUTHORS_WITH_QUALS}} if authors else {}),
        **({"passage_check": _counts(check)} if (check := _passage_warning(result)) else {}),
    }


def _many_joined(result: CutResult) -> int:
    """How many characters joining the passages kept in the card, or 0 when that is not worth saying."""
    return result.characters_joined if result.characters_joined > MANY_CHARACTERS_JOINED else 0


def _no_credentials(authors: Sequence[str]) -> str:
    """The sentence that says no credential was found, naming each author."""
    return (
        f"none were found for {', '.join(authors)}: no page read for this cite states one. Look them up "
        "before you read the card."
    )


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
    counts = check.counted()
    pieces = sum(count.pieces for count in counts.missing)
    kinds = ", ".join(f"{count.kind.in_words}: {count.characters}" for count in counts.missing)
    unsure = all(count.kind is TextKind.UNCLEAR for count in counts.missing)
    return CardNote(
        "Left out",
        f"This card {'may leave' if unsure else 'leaves'} out part of the article between its first and last "
        f"words. The page has {pieces} {'piece' if pieces == 1 else 'pieces'} of text there that the card "
        f"lacks, {counts.characters} characters ({kinds}). The first starts "
        f"\u201c{_first_words(check.missing[0])}\u201d. {_NOT_IN_A_ROUND}",
    )


def _first_words(missing: MissingText) -> str:
    """The first few of a page's words, as plain text on one line."""
    words = "".join(sign if sign.isprintable() else " " for sign in missing.opening).split()
    whole = missing.characters <= len(missing.opening)
    # An opening shorter than its text may end inside a word.
    kept = words[:_OPENING_WORDS] if whole or len(words) == 1 else words[:-1][:_OPENING_WORDS]
    return " ".join(kept) + ("" if whole and len(kept) == len(words) else "\u2026")
