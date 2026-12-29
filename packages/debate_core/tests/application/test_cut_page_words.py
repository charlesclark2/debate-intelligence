"""What the Cut a card page says about a running job, its missing text and who holds what was sent."""

from __future__ import annotations

from dataclasses import replace

import pytest

from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.page_words import (
    cite_check_words,
    cite_gap_words,
    coach_cite_gap_words,
    every_word_underlined_words,
    joined_card_words,
    long_card_words,
    missing_text_words,
    progress_words,
    what_removing_leaves,
    where_the_text_goes,
)
from debate_core.application.cut_jobs.record import CutStage, CutState, kept_back
from debate_core.application.tub.identity import Role
from debate_core.domain.citation import CITATION_FIELD_NAMES
from debate_core.retrieval.passage_check import MissingCount, PassageCounts, TextKind, Uncheckable


def lacking(**pieces: int) -> PassageCounts:
    return PassageCounts(
        tuple(MissingCount(kind, pieces[kind.name], 987) for kind in TextKind if kind.name in pieces)
    )


@pytest.mark.parametrize(
    ("passage", "said"),
    [
        (PassageCounts(), ()),
        (lacking(HEADING=1), ("This card is missing 1 section heading from the article.",)),
        (
            lacking(TABLE=2, HEADING=1, PARAGRAPH=3),
            ("This card is missing 2 tables, 1 section heading and 3 paragraphs from the article.",),
        ),
        (
            lacking(UNCLEAR=1),
            (
                "The article's page has 1 more piece of text inside this passage. "
                "It may or may not be part of the article.",
            ),
        ),
        (
            lacking(BOX=1, UNCLEAR=2),
            (
                "This card is missing 1 box of text from the article.",
                "The article's page has 2 more pieces of text inside this passage. "
                "They may or may not be part of the article.",
            ),
        ),
        (
            lacking(HEADING=1, FORMULA=1, RAISED_NUMBER=2),
            (
                "This card is missing 1 section heading from the article.",
                "The article has 1 formula and 2 raised numbers inside this passage that the card leaves out "
                "or may show wrongly, such as 104 for 10 to the 4th power.",
            ),
        ),
        (None, ("This card was not checked for missing text.",)),
        (
            PassageCounts(uncheckable=Uncheckable.NOT_A_WEB_PAGE),
            ("This card could not be checked for missing text, because the article is not a web page.",),
        ),
        (
            replace(lacking(FORMULA=1, RAISED_NUMBER=2), uncheckable=Uncheckable.NOT_A_WEB_PAGE),
            (
                "This card could not be checked for missing text, because the article is not a web page.",
                "The article has 1 formula and 2 raised numbers inside this passage that the card leaves out "
                "or may show wrongly, such as 104 for 10 to the 4th power.",
            ),
        ),
    ],
)
def test_the_cut_page_names_what_a_card_lacks_by_kind_and_count(
    passage: PassageCounts | None, said: tuple[str, ...]
) -> None:
    assert missing_text_words(passage) == said


@pytest.mark.parametrize("kind", list(TextKind))
def test_the_cut_page_has_words_for_every_kind_of_missing_text(kind: TextKind) -> None:
    (one,) = missing_text_words(lacking(**{kind.name: 1}))
    (two,) = missing_text_words(lacking(**{kind.name: 2}))

    assert "1 " in one and "2 " in two
    assert "987" not in one, "a student is told how many pieces, not how many letters"


@pytest.mark.parametrize("reason", list(Uncheckable))
def test_the_cut_page_says_why_a_card_could_not_be_checked(reason: Uncheckable) -> None:
    (said,) = missing_text_words(PassageCounts(uncheckable=reason))

    assert said.startswith("This card could not be checked for missing text, because ")
    assert reason.value not in said


def test_the_cut_page_says_what_a_running_job_is_doing() -> None:
    said = [progress_words(CutState.QUEUED, None), progress_words(CutState.RUNNING, None)]
    said += [progress_words(CutState.RUNNING, stage) for stage in CutStage]

    assert len(set(said)) == len(said)
    assert all(words.endswith(".") for words in said)
    assert progress_words(CutState.RUNNING, CutStage.READING_ARTICLE) == "Reading an article."


def test_the_cut_page_says_which_company_gets_the_text_and_how_long_it_keeps_it() -> None:
    assert where_the_text_goes(ModelCompany.AMAZON) == (
        "Your sentence and the article are sent to Amazon, which runs the AI and keeps nothing."
    )
    assert where_the_text_goes(ModelCompany.ANTHROPIC) == (
        "Your sentence and the article are sent to Anthropic, which runs the AI. Anthropic keeps them for "
        "up to 30 days, or longer if its safety checks flag them."
    )


def test_deleting_a_cut_says_what_anthropic_may_still_hold_and_nothing_of_the_kind_for_amazon() -> None:
    assert what_removing_leaves(ModelCompany.ANTHROPIC) == (
        "It does not delete the copy Anthropic may hold, which Anthropic keeps for up to 30 days, or longer "
        "if its safety checks flagged it."
    )
    assert what_removing_leaves(ModelCompany.AMAZON) is None
    assert what_removing_leaves(None) is None, "every job from before the company was kept was Amazon's"


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        ((), None),
        (("authors",), "Check the author. This site could not confirm it."),
        (("author_credentials",), "Check the author's credentials. This site could not confirm them."),
        (("authors", "published_at"), "Check the author and the date. This site could not confirm them."),
        (
            CITATION_FIELD_NAMES,
            "Check the author, the author's credentials, the title, the publication, the date, the link and "
            "the accessed date. This site could not confirm them.",
        ),
    ],
)
def test_the_cut_page_names_each_part_of_the_cite_nobody_confirmed(
    fields: tuple[str, ...], said: str | None
) -> None:
    assert cite_check_words(fields) == said


@pytest.mark.parametrize(
    ("gaps", "student", "coach"),
    [
        ((), None, None),
        (
            ("published_at",),
            "This site could not confirm the date, so the cite says [ADD DATE]. Open the article, find it "
            "there, and type it in where the mark is. Don't guess. If you can't find it, ask your coach. "
            "Put the year where it says [ADD YEAR].",
            "Cite gap: the date. The student was told to add what is missing.",
        ),
        (
            ("title",),
            "This site could not confirm the title, so the cite says [ADD TITLE]. Open the article, find it "
            "there, and type it in where the mark is. Don't guess. If you can't find it, ask your coach.",
            "Cite gap: the title. The student was told to add what is missing.",
        ),
        (
            ("authors", "published_at"),
            "This site could not confirm the author and the date, so the cite says [ADD AUTHOR] and "
            "[ADD DATE]. Open the article, find them there, and type them in where the marks are. Don't "
            "guess. If you can't find one, ask your coach. Put the year where it says [ADD YEAR].",
            "Cite gap: the author, the date. The student was told to add what is missing.",
        ),
        (
            ("authors", "title", "publication"),
            "This site could not confirm the author, the title and the publication, so the cite says "
            "[ADD AUTHOR], [ADD TITLE] and [ADD PUBLICATION]. Open the article, find them there, and type "
            "them in where the marks are. Don't guess. If you can't find one, ask your coach.",
            "Cite gap: the author, the title, the publication. The student was told to add what is missing.",
        ),
        (
            ("authors", "title", "publication", "published_at"),
            "This site could not confirm the author, the title, the publication and the date, so the cite "
            "says [ADD AUTHOR], [ADD TITLE], [ADD PUBLICATION] and [ADD DATE]. Open the article, find them "
            "there, and type them in where the marks are. Don't guess. If you can't find one, ask your "
            "coach. Put the year where it says [ADD YEAR].",
            "Cite gap: the author, the title, the publication, the date. The student was told to add what is "
            "missing.",
        ),
    ],
    ids=["none", "date", "title", "two", "three", "four"],
)
def test_the_cut_pages_name_each_gap_of_a_cite_in_the_coachs_words(
    gaps: tuple[str, ...], student: str | None, coach: str | None
) -> None:
    """Approved by the coach on 2026-12-28 (`v1-e42-t26`)."""
    assert (cite_gap_words(gaps), coach_cite_gap_words(gaps)) == (student, coach)


def test_the_cut_page_warns_of_a_card_with_every_word_underlined_and_of_no_other() -> None:
    """The coach's words, approved on 2026-12-27 (`v1-e42-t15`). None is a record that does not say."""
    assert every_word_underlined_words(True) == (
        "Every word of this card is underlined, so nothing on it shows what to read. Choose what you will "
        "read, and take the underline off the rest, before you use this card in a round."
    )
    assert (every_word_underlined_words(False), every_word_underlined_words(None)) == (None, None)


@pytest.mark.parametrize(
    ("role", "joins", "said"),
    [
        (
            Role.STUDENT,
            True,
            (
                "This card joins two parts of the article that are far apart, with everything between them, "
                "so it can't be copied or downloaded. Cut it again and ask for one claim.",
                "This cut doesn't count as one of your cuts for the day.",
            ),
        ),
        (
            Role.STUDENT,
            None,
            (
                "This site can't tell whether this card joins two distant parts of the article, so it can't "
                "be copied or downloaded. Cut it again.",
            ),
        ),
        (Role.STUDENT, False, ()),
        (
            Role.COACH,
            True,
            (
                "This card joins two parts of the article that are far apart, with everything between them. "
                "Cut it again and ask for one claim.",
            ),
        ),
        (Role.COACH, None, ()),
        (Role.COACH, False, ()),
    ],
)
def test_the_cut_page_says_in_the_coachs_words_that_a_card_joins_two_distant_parts(
    role: Role, joins: bool | None, said: tuple[str, ...]
) -> None:
    """Approved on 2026-12-27 (`v1-e42-t22`). None is a record that does not say."""
    assert joined_card_words(joins, kept_back(joins, role)) == said


def test_the_cut_page_warns_of_a_card_over_750_words_with_the_cards_own_count() -> None:
    """The coach's words, approved on 2026-12-27 (`v1-e42-t15`)."""
    assert long_card_words(2_400) == (
        "This card is 2,400 words long. Most cards are 750 words or fewer. Before you use it in a round, "
        "choose which underlined words you will read. To make it shorter, cut it again and ask for one "
        "claim, or trim it from its start or its end. Never take words out of the middle."
    )
    assert (long_card_words(751) or "").startswith("This card is 751 words long.")
    assert (long_card_words(750), long_card_words(0)) == (None, None)
