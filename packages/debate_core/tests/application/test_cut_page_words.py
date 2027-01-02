"""What the Cut a card page says about a running job, its missing text and who holds what was sent."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from debate_core.application.cite_answers import AnswerProblem, CiteAnswers, GapAnswer, StatedDate
from debate_core.application.cut_jobs.finished_card import NoCredentials
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.page_words import (
    answer_problem_words,
    cite_check_words,
    coach_cite_gap_words,
    every_word_underlined_words,
    finish_the_cite_words,
    gap_card_words,
    joined_card_words,
    long_card_words,
    missing_text_words,
    no_credentials_words,
    own_limits_words,
    progress_words,
    what_removing_leaves,
    where_the_text_goes,
)
from debate_core.application.cut_jobs.record import CutStage, CutState, kept_back
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS, OwnLimit, OwnLimits, Tally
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
            PassageCounts(lacking(FORMULA=1, RAISED_NUMBER=2).missing, Uncheckable.NOT_A_WEB_PAGE),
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


@pytest.mark.parametrize(
    ("reached", "today", "said"),
    [
        (
            (OwnLimit.CUTS_A_DAY,),
            Tally(cuts=3, committed_microusd=305_001),
            "You have reached your limit of 3 cuts a day. So far today: 3 cuts counted and $0.31 spent.",
        ),
        (
            (OwnLimit.DOLLARS_A_DAY,),
            Tally(cuts=1, committed_microusd=750_000, at_full_price=1),
            "Your $1.50 a day has no room for another cut, which may cost up to $0.75. So far today: 1 cut "
            "counted and $0.75 spent, with $0.75 for each cut whose cost is not known.",
        ),
        (
            (OwnLimit.CUTS_A_DAY, OwnLimit.REQUESTS_AN_HOUR),
            Tally(),
            "You have reached your limit of 3 cuts a day. You have reached your limit of 6 requests an hour. "
            "So far today: 0 cuts counted and $0.00 spent.",
        ),
    ],
    ids=["count", "dollars", "two-of-them"],
)
def test_the_cut_page_says_which_of_the_coachs_own_limits_is_reached_and_what_the_day_cost(
    reached: tuple[OwnLimit, ...], today: Tally, said: str
) -> None:
    """`v1-e42-t18`. A cost is rounded up to the cent, so it is never said to be less than it was."""
    assert own_limits_words(OwnLimits(reached, today, WEB_CUT_CAPS["dev"])) == said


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


MODEL_WROTE_THEM = (
    "Check the author's credentials in the article. An AI model wrote them, and this site could not confirm "
    "them."
)
"""The coach's words of 2026-12-31 (`v1-e42-t10`)."""


@pytest.mark.parametrize(
    ("fields", "by_model", "said"),
    [
        ((), False, None),
        (("authors",), False, "Check the author. This site could not confirm it."),
        (("author_credentials",), False, "Check the author's credentials. This site could not confirm them."),
        (
            ("authors", "published_at"),
            False,
            "Check the author and the date. This site could not confirm them.",
        ),
        (("author_credentials",), True, MODEL_WROTE_THEM),
        (
            ("author_credentials", "title"),
            True,
            f"Check the title. This site could not confirm it. {MODEL_WROTE_THEM}",
        ),
        (
            CITATION_FIELD_NAMES,
            False,
            "Check the author, the author's credentials, the title, the publication, the date, the link and "
            "the accessed date. This site could not confirm them.",
        ),
    ],
)
def test_the_cut_page_names_each_part_of_the_cite_nobody_confirmed(
    fields: tuple[str, ...], by_model: bool, said: str | None
) -> None:
    assert cite_check_words(fields, model_wrote_credentials=by_model) == said


def test_the_cut_page_says_in_the_coachs_words_whose_credentials_were_not_found() -> None:
    """The coach's two sentences of 2026-12-30, and the first in the plural (`v1-e42-t10`)."""
    assert {lacking: no_credentials_words(lacking) for lacking in (None, *NoCredentials)} == {
        None: None,
        NoCredentials.THE_AUTHOR: "This site found no credentials for the author. Look for them in the "
        "article, or look the author up.",
        NoCredentials.THE_AUTHORS: "This site found no credentials for the authors. Look for them in the "
        "article, or look the authors up.",
        NoCredentials.SOME_AUTHORS: "This site found no credentials for some of the authors. Look for them "
        "in the article, or look the authors up.",
    }


CHECKED = (
    "An AI model chose this passage and wrote the tag. The card's words were checked against the article."
)
AT = datetime(2026, 12, 31, 5, 59, tzinfo=UTC)
"""Still December 30 in Chicago."""
AUTHOR, DATE = GapAnswer("authors", ("Mara Quell",)), GapAnswer("published_at", StatedDate(1987))
NO_AUTHOR, NO_DATE = GapAnswer("authors", None), GapAnswer("published_at", None)
TITLE, PUBLICATION = GapAnswer("title", "Gusts"), GapAnswer("publication", "Bugle")


@pytest.mark.parametrize(
    ("gaps", "student", "coach", "joined"),
    [
        (
            ("authors", "published_at"),
            "This site could not confirm the author and the date. Open the article, find them there, and "
            "type them in. Don't guess. If the article doesn't give an author or a date, say so below. If "
            "you aren't sure, ask your coach.",
            "Cite gap: the author, the date. The student has not added them, so the card can't be copied or "
            "downloaded.",
            "Cite gap: the author, the date. This card is also joined, so the student is not asked to add "
            "them.",
        ),
        (
            ("published_at",),
            "This site could not confirm the date. Open the article, find it there, and type it in. Don't "
            "guess. If the article doesn't give a date, say so below. If you aren't sure, ask your coach.",
            "Cite gap: the date. The student has not added it, so the card can't be copied or downloaded.",
            "Cite gap: the date. This card is also joined, so the student is not asked to add it.",
        ),
        (
            ("title", "publication"),
            "This site could not confirm the title and the publication. Open the article, find them there, "
            "and type them in. Don't guess. If you aren't sure, ask your coach.",
            "Cite gap: the title, the publication. The student has not added them, so the card can't be "
            "copied or downloaded.",
            "Cite gap: the title, the publication. This card is also joined, so the student is not asked to "
            "add them.",
        ),
    ],
    ids=["author-and-date", "date", "title-and-publication"],
)
def test_the_cut_pages_ask_for_each_missing_part_of_a_cite_in_the_coachs_words(
    gaps: tuple[str, ...], student: str, coach: str, joined: str
) -> None:
    """Approved by the coach on 2026-12-28 (`v1-e42-t27`), and so is every sentence below."""
    assert finish_the_cite_words(gaps, to_coach=False) == (
        student,
        "Your coach can see what you type here for 90 days.",
    )
    assert finish_the_cite_words(gaps, to_coach=True) == (
        student.removesuffix(" If you aren't sure, ask your coach."),
    )
    assert coach_cite_gap_words(gaps, None, is_joined=False) == (coach,)
    assert coach_cite_gap_words(gaps, None, is_joined=True) == (joined,)


@pytest.mark.parametrize(
    ("given", "added", "coach"),
    [
        (
            (AUTHOR, DATE),
            " You added the author and the date, and this site has not confirmed them.",
            ("Cite gap: the author, the date. Added by the student on December 30, not confirmed.",),
        ),
        (
            (NO_AUTHOR, TITLE, PUBLICATION, DATE),
            " You added the title, the publication and the date, and this site has not confirmed them.",
            (
                "Cite gap: the title, the publication, the date. Added by the student on December 30, not "
                "confirmed.",
                "Cite gap: the author. The student says that the article names no author.",
            ),
        ),
        (
            (AUTHOR, NO_DATE),
            " You added the author, and this site has not confirmed it.",
            (
                "Cite gap: the author. Added by the student on December 30, not confirmed.",
                "Cite gap: the date. The student says that the article gives no date.",
            ),
        ),
        (
            (NO_AUTHOR, NO_DATE),
            "",
            (
                "Cite gap: the author. The student says that the article names no author.",
                "Cite gap: the date. The student says that the article gives no date.",
            ),
        ),
    ],
    ids=["both", "three-and-no-author", "author-and-no-date", "neither"],
)
def test_the_cut_pages_say_which_parts_of_a_cite_were_added_and_which_the_article_lacks(
    given: tuple[GapAnswer, ...], added: str, coach: tuple[str, ...]
) -> None:
    answers = CiteAnswers(given, AT)

    assert gap_card_words(answers, is_kept_back=False) == (
        f"{CHECKED}{added} Check the whole cite before you use this card."
    )
    assert coach_cite_gap_words(answers.parts, answers, is_joined=False) == coach


def test_the_cut_page_of_a_card_with_a_gap_says_first_that_its_cite_is_not_finished() -> None:
    assert gap_card_words(None, is_kept_back=False) == (
        f"{CHECKED} The cite is not finished, so this card can't be copied or downloaded yet. The rest of "
        "the cite may be wrong, so check all of it."
    )
    assert gap_card_words(None, is_kept_back=True) == (
        f"{CHECKED} The cite is not finished, and the rest of it may be wrong, so check all of it before you "
        "use this card."
    )


def test_the_cut_page_says_what_is_wrong_with_each_part_of_a_cite_in_the_coachs_words() -> None:
    said = {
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
        **{
            (part, AnswerProblem.NOT_USABLE): (
                "That is too long, or has a character this site can't use. Type it again."
            )
            for part in ("authors", "title", "publication")
        },
    }

    assert {asked: answer_problem_words(*asked) for asked in said} == said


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
