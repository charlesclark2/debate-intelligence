"""What the Cut a card page says about a job: its progress, what to check, who holds what was sent.

`v1-e42-t04`. The words are for a high school student. A failure's are
:func:`~debate_core.application.cut_jobs.record.failure_message`, a refusal's are
:func:`~debate_core.application.cut_jobs.spending.refusal_message`, and a card type's plain line is
:func:`~debate_core.application.cut_jobs.choices.what_a_card_type_shows`. No sentence here holds a word of the
article, or anything a person typed for a gap in a cite. What is said of such a gap (`v1-e42-t27`) is in the
words the coach approved on 2026-12-28. Only :func:`own_limits_words` holds a dollar figure, and it is said to
the coach alone (`v1-e42-t18`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from debate_core.application import cite_choice
from debate_core.application.budget import BUDGET_MONTH_ZONE
from debate_core.application.cite_answers import MAY_BE_NONE, AnswerProblem, CiteAnswers
from debate_core.application.cut_jobs.finished_card import NoCredentials
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutStage, CutState, KeptBack
from debate_core.application.cut_jobs.spending import (
    RESERVED_MICROUSD,
    SUBMISSIONS_AN_HOUR,
    OwnLimit,
    OwnLimits,
)
from debate_core.evidence.card_length import LONG_CARD_WORDS
from debate_core.retrieval.passage_check import MAY_BE_ONLY_AN_ABSTRACT, PassageCounts, TextKind, Uncheckable

__all__ = [
    "ADDED_BY_THE_READER",
    "ADDED_BY_THE_STUDENT",
    "ARTICLE_GIVES_NONE",
    "CITE_NOT_FINISHED",
    "LOOK_IN_THE_ARTICLE",
    "answer_problem_words",
    "cite_check_words",
    "coach_cite_gap_words",
    "coach_gives_none_words",
    "dollars",
    "every_word_underlined_words",
    "finish_the_cite_words",
    "gap_card_words",
    "joined_card_words",
    "kept_back_words",
    "long_card_words",
    "missing_text_words",
    "no_credentials_words",
    "own_limits_words",
    "progress_words",
    "short_text_words",
    "what_removing_leaves",
    "what_the_ai_does",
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

_CREDENTIALS: Final = "author_credentials"
_CITE_PARTS: Final = {
    "authors": "the author",
    _CREDENTIALS: "the author's credentials",
    "title": "the title",
    "publication": "the publication",
    "published_at": "the date",
    "canonical_url": "the link",
    "accessed_at": "the accessed date",
}

LOOK_IN_THE_ARTICLE: Final = "Not confirmed. Look for it in the article."
"""What the table of the article says for a part the cite has a mark for (`v1-e42-t26`), whether its page
states nothing for it or something nobody could confirm."""

ADDED_BY_THE_READER: Final = "Added by you, not confirmed"
ADDED_BY_THE_STUDENT: Final = "Added by the student, not confirmed"
"""What the same table says beside a part a person answered: on their own page, and on the coach's."""

ARTICLE_GIVES_NONE: Final = {
    "authors": "The article names no author",
    "published_at": "The article gives no date",
}
"""The other answer to a gap, by cite field: on the form, and in the table once it is given."""

CITE_NOT_FINISHED: Final = (
    "This card's cite is not finished, so it can't be copied or downloaded yet. Fill in the missing parts on "
    "its page."
)
"""What both addresses answer while a gap has no answer."""

_AN_ANSWER: Final = {"authors": "an author", "published_at": "a date"}

_ANSWER_PROBLEMS: Final = {
    ("authors", AnswerProblem.MISSING): "Fill in the author, or say that the article names none.",
    ("title", AnswerProblem.MISSING): "Fill in the title.",
    ("publication", AnswerProblem.MISSING): "Fill in the publication.",
    ("published_at", AnswerProblem.MISSING): "Fill in the year, or say that the article gives no date.",
    ("published_at", AnswerProblem.NOT_A_DATE): "That isn't a date an article can have. Check it.",
    ("authors", AnswerProblem.BOTH): (
        "You typed an author and also said that the article names none. Choose one."
    ),
    ("published_at", AnswerProblem.BOTH): (
        "You typed a date and also said that the article gives none. Choose one."
    ),
}

_NOT_USABLE: Final = "That is too long, or has a character this site can't use. Type it again."
"""The coach's words of 2026-12-28 (`v1-e42-t05`), for any part that is typed as text."""

_REASONS: Final = {
    Uncheckable.NOT_A_WEB_PAGE: "the article is not a web page",
    Uncheckable.PAGE_MISSING: "our copy of the article's page is missing",
    Uncheckable.PAGE_UNREADABLE: "our copy of the article's page could not be read",
    Uncheckable.PAGE_DOES_NOT_MATCH: "our copy of the article's page does not match its text",
}


def own_limits_words(own: OwnLimits) -> str:
    """What the coach is told once a limit of their own is reached: which, and the day so far (`v1-e42-t18`).

    The cost is the account's whole committed money, so it has the dollars of cuts that gave their count back.
    """
    caps, today = own.caps, own.today
    limits = {
        OwnLimit.CUTS_A_DAY: f"You have reached your limit of {caps.account_day_cuts} cuts a day.",
        OwnLimit.DOLLARS_A_DAY: (
            f"Your {dollars(caps.account_day_microusd)} a day has no room for another cut, "
            f"which may cost up to {dollars(RESERVED_MICROUSD)}."
        ),
        OwnLimit.REQUESTS_AN_HOUR: f"You have reached your limit of {SUBMISSIONS_AN_HOUR} requests an hour.",
    }
    counted = f"{today.cuts} {'cut' if today.cuts == 1 else 'cuts'} counted"
    so_far = f"So far today: {counted} and {dollars(today.committed_microusd)} spent"
    if today.at_full_price:
        so_far += f", with {dollars(RESERVED_MICROUSD)} for each cut whose cost is not known"
    return " ".join([*(limits[limit] for limit in own.reached), f"{so_far}."])


def dollars(microusd: int) -> str:
    """Rounded up to a cent, so a cost is never said to be less than it was."""
    cents = -(-microusd // 10_000)
    return f"${cents // 100}.{cents % 100:02}"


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


def what_the_ai_does() -> str:
    """Said on the form. The coach's words of 2026-12-31 while `cite.choose` is promoted, which is when the
    worker asks a model for credentials (`v1-e42-t10`); without a pin, only what it then does."""
    if cite_choice.PROMOTED_CITE_CHOOSE_VERSION is None:
        return "An AI model chooses the passage and writes the tag."
    return (
        "An AI model chooses the passage, writes the tag, and looks in the article for the author's "
        "credentials."
    )


def cite_check_words(unconfirmed: Sequence[str], *, model_wrote_credentials: bool = False) -> str | None:
    """Which parts of the cite to check, by :attr:`FinishedCard.unconfirmed`; None when all are confirmed.
    Credentials a model wrote have a sentence of their own, the coach's of 2026-12-31 (`v1-e42-t10`)."""
    said: list[str] = []
    if others := [name for name in unconfirmed if not (model_wrote_credentials and name == _CREDENTIALS)]:
        them = "it" if len(others) == 1 and others[0] != _CREDENTIALS else "them"
        said.append(f"Check {_parts(others)}. This site could not confirm {them}.")
    if len(others) < len(unconfirmed):
        said.append(
            "Check the author's credentials in the article. An AI model wrote them, and this site could not "
            "confirm them."
        )
    return " ".join(said) or None


def no_credentials_words(lacking: NoCredentials | None) -> str | None:
    """That the site found no credentials for an author, by :attr:`FinishedCard.no_credentials`: the coach's
    words of 2026-12-30. "Found none" is true of every such card. That the article gives none might not be."""
    if lacking is None:
        return None
    whom, them = {
        NoCredentials.THE_AUTHOR: ("the author", "the author"),
        NoCredentials.THE_AUTHORS: ("the authors", "the authors"),
        NoCredentials.SOME_AUTHORS: ("some of the authors", "the authors"),
    }[lacking]
    return f"This site found no credentials for {whom}. Look for them in the article, or look {them} up."


def gap_card_words(answers: CiteAnswers | None, *, is_kept_back: bool) -> str:
    """The first words on the page of a card whose cite has a gap: what was checked, and how its cite stands.

    `is_kept_back` is a joined card on a student's page, whose cite nobody is asked to finish. After every
    part was said to be missing from the article, nothing was added, and nothing is said to have been."""
    checked = (
        "An AI model chose this passage and wrote the tag. The card's words were checked against the article."
    )
    if answers is not None:
        added = answers.added
        them = _it_or_them(added)
        by_hand = f" You added {_parts(added)}, and this site has not confirmed {them}." if added else ""
        return f"{checked}{by_hand} Check the whole cite before you use this card."
    if is_kept_back:
        return (
            f"{checked} The cite is not finished, and the rest of it may be wrong, so check all of it before "
            "you use this card."
        )
    return (
        f"{checked} The cite is not finished, so this card can't be copied or downloaded yet. The rest of "
        "the cite may be wrong, so check all of it."
    )


def finish_the_cite_words(gaps: Sequence[str], *, to_coach: bool) -> tuple[str, ...]:
    """What the form for a cite's missing parts says above its fields, a paragraph each. A coach has no coach
    to ask or to be seen by."""
    it = _it_or_them(gaps)
    said = [
        f"This site could not confirm {_parts(gaps)}. Open the article, find {it} there, and type {it} in. "
        "Don't guess."
    ]
    if can_be_none := [_AN_ANSWER[name] for name in gaps if name in MAY_BE_NONE]:
        said[0] += f" If the article doesn't give {' or '.join(can_be_none)}, say so below."
    if not to_coach:
        said[0] += " If you aren't sure, ask your coach."
        said.append("Your coach can see what you type here for 90 days.")
    return tuple(said)


def answer_problem_words(part: str, problem: AnswerProblem) -> str:
    """What the form says of one part it did not take."""
    return _NOT_USABLE if problem is AnswerProblem.NOT_USABLE else _ANSWER_PROBLEMS[part, problem]


def coach_gives_none_words(part: str) -> str:
    """What the coach's table says of a part a student answered that the article does not give."""
    none = ARTICLE_GIVES_NONE[part]
    return f"The student says that {none[0].lower()}{none[1:]}"


def coach_cite_gap_words(
    gaps: Sequence[str], answers: CiteAnswers | None, *, is_joined: bool
) -> tuple[str, ...]:
    """What the coach's list and page say of a student's card whose cite has a gap: a line for the parts
    that were typed in, and one for each the student says the article does not give. Nothing for a cite
    with no gap."""
    if not gaps:
        return ()
    if answers is None:
        then = (
            f"This card is also joined, so the student is not asked to add {_it_or_them(gaps)}."
            if is_joined
            else f"The student has not added {_it_or_them(gaps)}, so the card can't be copied or downloaded."
        )
        return (f"{_gap(gaps)} {then}",)
    day = answers.at.astimezone(BUDGET_MONTH_ZONE)
    none = tuple(f"{_gap([part])} {coach_gives_none_words(part)}." for part in answers.said_to_be_none)
    if not answers.added:
        return none
    return (f"{_gap(answers.added)} Added by the student on {day:%B} {day.day}, not confirmed.", *none)


def _gap(parts: Sequence[str]) -> str:
    return f"Cite gap: {', '.join(_CITE_PARTS[name] for name in parts)}."


def _parts(names: Sequence[str]) -> str:
    return _listed([_CITE_PARTS[name] for name in names])


def _it_or_them(names: Sequence[str]) -> str:
    return "it" if len(names) == 1 else "them"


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
