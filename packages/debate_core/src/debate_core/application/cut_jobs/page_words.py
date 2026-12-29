"""What the Cut a card page says about a job: its progress, what to check, who holds what was sent.

`v1-e42-t04`. The words are for a high school student. A failure's are
:func:`~debate_core.application.cut_jobs.record.failure_message`, a refusal's are
:func:`~debate_core.application.cut_jobs.spending.refusal_message`, and a card type's plain line is
:func:`~debate_core.application.cut_jobs.choices.what_a_card_type_shows`. No sentence here holds a dollar
figure or a word of the article.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from debate_core.application.cite_gaps import GAP_MARKS, YEAR_MARK
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutStage, CutState, KeptBack
from debate_core.evidence.card_length import LONG_CARD_WORDS
from debate_core.retrieval.passage_check import MAY_BE_ONLY_AN_ABSTRACT, PassageCounts, TextKind, Uncheckable

__all__ = [
    "LOOK_IN_THE_ARTICLE",
    "cite_check_words",
    "cite_gap_words",
    "coach_cite_gap_words",
    "every_word_underlined_words",
    "joined_card_words",
    "kept_back_words",
    "long_card_words",
    "missing_text_words",
    "progress_words",
    "short_text_words",
    "what_removing_leaves",
    "where_the_text_goes",
]

_STAGES: Final = {
    CutStage.READING_SENTENCE: "Reading your sentence.",
    CutStage.SEARCHING: "Searching for articles.",
    CutStage.READING_ARTICLE: "Reading an article.",
    CutStage.CUTTING: "Choosing the passage and marking it up.",
    CutStage.CHECKING: "Checking the card's words against the article.",
}

_KINDS: Final = {
    TextKind.BOX: ("box of text", "boxes of text"),
    TextKind.QUOTATION: ("set-off quotation", "set-off quotations"),
    TextKind.TABLE: ("table", "tables"),
    TextKind.HEADING: ("section heading", "section headings"),
    TextKind.POST: ("social media post", "social media posts"),
    TextKind.LIST: ("piece of a list", "pieces of lists"),
    TextKind.PARAGRAPH: ("paragraph", "paragraphs"),
    TextKind.WORDS: ("group of words inside a paragraph", "groups of words inside paragraphs"),
}
"""Every kind but UNCLEAR, which is not said to be missing (a person decides), and the two of `_SIGNS`."""

_SIGNS: Final = {
    TextKind.FORMULA: ("formula", "formulas"),
    TextKind.RAISED_NUMBER: ("raised number", "raised numbers"),
}
"""What a card may have, but not as its page shows it."""

_CITE_PARTS: Final = {
    "authors": "the author",
    "author_credentials": "the author's credentials",
    "title": "the title",
    "publication": "the publication",
    "published_at": "the date",
    "canonical_url": "the link",
    "accessed_at": "the accessed date",
}

LOOK_IN_THE_ARTICLE: Final = "Not confirmed. Look for it in the article."
"""What the table of the article says for a part the cite has a mark for (`v1-e42-t26`), whether its page
states nothing for it or something nobody could confirm."""

_REASONS: Final = {
    Uncheckable.NOT_A_WEB_PAGE: "the article is not a web page",
    Uncheckable.PAGE_MISSING: "our copy of the article's page is missing",
    Uncheckable.PAGE_UNREADABLE: "our copy of the article's page could not be read",
    Uncheckable.PAGE_DOES_NOT_MATCH: "our copy of the article's page does not match its text",
}


def progress_words(state: CutState, stage: CutStage | None) -> str:
    """What a job that has not ended is doing."""
    if state is CutState.QUEUED:
        return "Waiting to start."
    return "Starting." if stage is None else _STAGES[stage]


def missing_text_words(passage: PassageCounts | None) -> tuple[str, ...]:
    """What the student is warned of, one sentence or two a line; nothing when the card lacks nothing.

    None is a job recorded without the check, which is not the same as one that found nothing.
    """
    if passage is None:
        return ("This card was not checked for missing text.",)
    pieces = {found.kind: found.pieces for found in passage.missing}
    unclear = pieces.pop(TextKind.UNCLEAR, 0)
    signs = [f"{count} {_SIGNS[kind][count != 1]}" for kind in _SIGNS if (count := pieces.pop(kind, 0))]
    said: list[str] = []
    if passage.uncheckable is not None:
        # A PDF: its formulas and raised numbers are found all the same, and nothing else is.
        said.append(
            f"This card could not be checked for missing text, because {_REASONS[passage.uncheckable]}."
        )
    if pieces:
        parts = [f"{count} {_KINDS[kind][count != 1]}" for kind, count in pieces.items()]
        said.append(f"This card is missing {_listed(parts)} from the article.")
    if signs:
        said.append(
            f"The article has {_listed(signs)} inside this passage that the card leaves out or may show "
            "wrongly, such as 104 for 10 to the 4th power."
        )
    if unclear:
        more, they = ("piece", "It") if unclear == 1 else ("pieces", "They")
        said.append(
            f"The article's page has {unclear} more {more} of text inside this passage. "
            f"{they} may or may not be part of the article."
        )
    return tuple(said)


def short_text_words(passage: PassageCounts | None) -> str | None:
    """That the card may be from an abstract alone (`v1-e09-t70`), when the job's record says so."""
    return MAY_BE_ONLY_AN_ABSTRACT if passage is not None and passage.may_be_only_an_abstract else None


def every_word_underlined_words(every_word: bool | None) -> str | None:
    """That nothing on the card shows what to read (`v1-e42-t15`); None when a word is left bare, and for a
    job recorded before its record kept this."""
    if not every_word:
        return None
    return (
        "Every word of this card is underlined, so nothing on it shows what to read. Choose what you will "
        "read, and take the underline off the rest, before you use this card in a round."
    )


def long_card_words(words: int) -> str | None:
    """That a card of `words` words is long (`v1-e42-t15`), past the command line's own limit; else None."""
    if words <= LONG_CARD_WORDS:
        return None
    return (
        f"This card is {words:,} words long. Most cards are {LONG_CARD_WORDS} words or fewer. Before you use "
        "it in a round, choose which underlined words you will read. To make it shorter, cut it again and "
        "ask for one claim, or trim it from its start or its end. Never take words out of the middle."
    )


_KEPT_BACK: Final = {
    KeptBack.JOINS_DISTANT_PARTS: (
        "This card joins two parts of the article that are far apart, with everything between them, so it "
        "can't be copied or downloaded. Cut it again and ask for one claim."
    ),
    KeptBack.NOT_KNOWN: (
        "This site can't tell whether this card joins two distant parts of the article, so it can't be "
        "copied or downloaded. Cut it again."
    ),
}


def kept_back_words(why: KeptBack) -> str:
    """Why a finished card can't be copied or downloaded (`v1-e42-t22`), on its page and at both addresses."""
    return _KEPT_BACK[why]


def joined_card_words(joins_distant_parts: bool | None, why: KeptBack | None) -> tuple[str, ...]:
    """What a finished card's page says of its joining two distant parts (`v1-e42-t22`), a sentence or two a
    line. `why` is what keeps it from this reader, None for one who may take it. Nothing when the card joins
    none, and nothing for the coach when its record does not say.

    That the cut doesn't count is said only where
    :func:`~debate_core.application.cut_jobs.spending.settlement_of` gave the count back.
    """
    if why is KeptBack.JOINS_DISTANT_PARTS:
        return (kept_back_words(why), "This cut doesn't count as one of your cuts for the day.")
    if why is not None:
        return (kept_back_words(why),)
    if joins_distant_parts:
        return (
            "This card joins two parts of the article that are far apart, with everything between them. Cut "
            "it again and ask for one claim.",
        )
    return ()


def cite_check_words(unconfirmed: Sequence[str]) -> str | None:
    """Which parts of the cite to check, by :attr:`FinishedCard.unconfirmed`; None when all are confirmed."""
    if not unconfirmed:
        return None
    parts = _listed([_CITE_PARTS[name] for name in unconfirmed])
    them = "it" if len(unconfirmed) == 1 and unconfirmed[0] != "author_credentials" else "them"
    return f"Check {parts}. This site could not confirm {them}."


def cite_gap_words(gaps: Sequence[str]) -> str | None:
    """Which parts of the cite the student is to add, and how (`v1-e42-t26`, the coach's words of 2026-12-28),
    by :attr:`FinishedCard.cite_gaps`; None for a cite with none."""
    if not gaps:
        return None
    parts, marks = _listed([_CITE_PARTS[name] for name in gaps]), _listed([GAP_MARKS[name] for name in gaps])
    then = (
        "find it there, and type it in where the mark is. Don't guess. If you can't find it, ask your coach."
        if len(gaps) == 1
        else "find them there, and type them in where the marks are. Don't guess. If you can't find one, ask "
        "your coach."
    )
    said = f"This site could not confirm {parts}, so the cite says {marks}. Open the article, {then}"
    return f"{said} Put the year where it says {YEAR_MARK}." if "published_at" in gaps else said


def coach_cite_gap_words(gaps: Sequence[str]) -> str | None:
    """What the coach's pages say of the same card; None for a cite with no gap."""
    if not gaps:
        return None
    parts = ", ".join(_CITE_PARTS[name] for name in gaps)
    return f"Cite gap: {parts}. The student was told to add what is missing."


def _listed(parts: Sequence[str]) -> str:
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"


def where_the_text_goes(company: ModelCompany) -> str:
    """Said on the form: who is sent the sentence and the article, and how long they may keep them."""
    if company is ModelCompany.AMAZON:
        return "Your sentence and the article are sent to Amazon, which runs the AI and keeps nothing."
    return (
        "Your sentence and the article are sent to Anthropic, which runs the AI. Anthropic keeps them for "
        "up to 30 days, or longer if its safety checks flag them."
    )


def what_removing_leaves(company: ModelCompany | None) -> str | None:
    """Said beside *Remove from my list*: what a job sent to `company` leaves with that company."""
    if company is not ModelCompany.ANTHROPIC:
        return None
    return (
        "It does not delete the copy Anthropic may hold, which Anthropic keeps for up to 30 days, or longer "
        "if its safety checks flagged it."
    )
