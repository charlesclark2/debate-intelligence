"""What the Cut a card page says about a job: its progress, its missing text, who holds what was sent.

`v1-e42-t04`. The words are for a high school student. A failure's are
:func:`~debate_core.application.cut_jobs.record.failure_message`, a refusal's are
:func:`~debate_core.application.cut_jobs.spending.refusal_message`, and a card type's plain line is
:func:`~debate_core.application.cut_jobs.choices.what_a_card_type_shows`. No sentence here holds a dollar
figure or a word of the article.
"""

from __future__ import annotations

from typing import Final

from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutStage, CutState
from debate_core.retrieval.passage_check import PassageCounts, TextKind, Uncheckable

__all__ = ["missing_text_words", "progress_words", "what_deleting_leaves", "where_the_text_goes"]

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
"""Every kind but UNCLEAR, which is not said to be missing: a person decides."""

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
    if passage.uncheckable is not None:
        return (f"This card could not be checked for missing text, because {_REASONS[passage.uncheckable]}.",)
    pieces = {found.kind: found.pieces for found in passage.missing}
    unclear = pieces.pop(TextKind.UNCLEAR, 0)
    said: list[str] = []
    if pieces:
        parts = [f"{count} {_KINDS[kind][count != 1]}" for kind, count in pieces.items()]
        listed = parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"
        said.append(f"This card is missing {listed} from the article.")
    if unclear:
        more, they = ("piece", "It") if unclear == 1 else ("pieces", "They")
        said.append(
            f"The article's page has {unclear} more {more} of text inside this passage. "
            f"{they} may or may not be part of the article."
        )
    return tuple(said)


def where_the_text_goes(company: ModelCompany) -> str:
    """Said on the form: who is sent the sentence and the article, and how long they may keep them."""
    if company is ModelCompany.AMAZON:
        return "Your sentence and the article are sent to Amazon, which runs the AI and keeps nothing."
    return (
        "Your sentence and the article are sent to Anthropic, which runs the AI. Anthropic keeps them for "
        "up to 30 days, or longer if its safety checks flag them."
    )


def what_deleting_leaves(company: ModelCompany | None) -> str | None:
    """Said beside the delete button: what deleting a job sent to `company` does not delete."""
    if company is not ModelCompany.ANTHROPIC:
        return None
    return (
        "It does not delete the copy Anthropic may hold, which Anthropic keeps for up to 30 days, or longer "
        "if its safety checks flagged it."
    )
