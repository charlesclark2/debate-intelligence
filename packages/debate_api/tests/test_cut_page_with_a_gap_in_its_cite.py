"""The pages of a cut whose card has a gap in its cite: what they say, and that none has the value
(`v1-e42-t26`, the coach's words of 2026-12-28).

Each card here still holds what the page guessed, which the worker takes out before it stores one
(`packages/debate_core/tests/application/test_cut_job_on_a_page_with_a_gap_in_its_cite.py`): no page may show
it even then. Every name, title and date is made up.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final

import pytest

from debate_core.application.cut_jobs.page_words import cite_gap_words, coach_cite_gap_words
from debate_core.domain import Card, CitationField, CitationFieldSource, VerificationStatus
from debate_core.testing.builders import build_card, build_citation

from .test_cut_job_routes import WORD_FILE, OpenCutting
from .test_cut_page import finished, markup, words

CONFIRMED_FIRST: Final = (
    "An AI model chose this passage and wrote the tag. The card's words were checked against the article. "
    "the cite yourself before you use this card. Its author and date were read from the article's page and "
    "may be wrong."
)
UNFINISHED_FIRST: Final = (
    "An AI model chose this passage and wrote the tag. The card's words were checked against the article. "
    "The cite is not finished, and the rest of it may be wrong, so check all of it before you use this card."
)
LOOK: Final = "Not confirmed. Look for it in the article."
ALL_FOUR: Final = ("authors", "title", "publication", "published_at")
GUESSES: Final[dict[str, CitationField[Any]]] = {
    "authors": CitationField[tuple[str, ...]](
        value=("Zephyrine Quarrel",), source=CitationFieldSource.HEURISTIC, raw="by Zephyrine Quarrel"
    ),
    "title": CitationField[str](value="Gusts Over Slate", source=CitationFieldSource.HEURISTIC, raw="Gusts"),
    "publication": CitationField[str](value="The Slate Bugle", source=CitationFieldSource.HEURISTIC),
    "published_at": CitationField[datetime](
        value=datetime(1987, 3, 5, tzinfo=UTC), source=CitationFieldSource.HEURISTIC, raw="05/03/1987"
    ),
}
VALUES: Final = ("Zephyrine", "Quarrel", "Gusts", "Bugle", "1987", "March 5", " 87 ", "05/03")
MARKS: Final = {
    "authors": "[ADD AUTHOR]",
    "title": "[ADD TITLE]",
    "publication": "[ADD PUBLICATION]",
    "published_at": "[ADD DATE]",
}


@pytest.fixture
def cutting(auth_world: Any) -> OpenCutting:
    return OpenCutting(auth_world)


def guessing(*gaps: str) -> Card:
    cite = build_citation().evolve(**{name: GUESSES[name] for name in gaps})
    return build_card(verification_status=VerificationStatus.UNVERIFIED, citation=cite)


def finished_with(cutting: OpenCutting, *gaps: str, role: str = "student", joins: bool = False) -> str:
    cutting.world.login.add_account("debater.one", role)
    return finished(cutting, guessing(*gaps), cite_gaps=gaps, joins_distant_parts=joins)


@pytest.mark.parametrize(
    "gaps", [*((name,) for name in ALL_FOUR), ALL_FOUR], ids=["author", "title", "publication", "date", "all"]
)
def test_a_cut_with_gaps_in_its_cite_marks_them_everywhere_and_shows_no_value_anywhere(
    cutting: OpenCutting, gaps: tuple[str, ...]
) -> None:
    path = finished_with(cutting, *gaps)
    browser = cutting.world.browser

    page, listed = markup(cutting, path), markup(cutting, "/cut")
    copied, file = browser.get(f"{path}/copy"), browser.get(f"{path}/card.docx")
    status = browser.get(f"{path}/status")
    cutting.coach()
    coachs_page = markup(cutting, f"/coach{path.replace('/cut/', '/cuts/')}")
    coachs_list = markup(cutting, "/coach/cuts")

    said, warning, mark = words(page), cite_gap_words(gaps), coach_cite_gap_words(gaps)
    assert warning is not None and mark is not None
    assert said.index(UNFINISHED_FIRST) < said.index("[ADD ") < said.index(warning) < said.index(LOOK)
    assert CONFIRMED_FIRST not in said
    assert said.count(LOOK) == len(gaps) and page.index("data-tub-cite-gap") < page.index("data-tub-copy=")
    assert "Card ready, cite not finished." in words(listed)
    for shown in (words(coachs_page), words(coachs_list)):
        assert mark in shown and "Card ready, cite not finished" in shown and "erified" not in shown
    cite = copied.json()["text"].splitlines()[1]
    assert cite in said and cite in words(coachs_page)
    assert [MARKS[name] in cite for name in ALL_FOUR] == [name in gaps for name in ALL_FOUR]
    assert ("[ADD YEAR] [" in cite) is ("published_at" in gaps)
    assert (file.content, status.json()) == (WORD_FILE, {"final": True})
    answers = {
        "page": page,
        "list": listed,
        "copy": copied.text,
        "status": status.text,
        "coach's page": coachs_page,
        "coach's list": coachs_list,
    }
    assert [(where, value) for where, text in answers.items() for value in VALUES if value in text] == []


@pytest.mark.parametrize("role", ["student", "coach"])
def test_a_joined_cut_with_a_gap_is_given_to_a_coach_and_tells_no_student_to_finish_it(
    cutting: OpenCutting, role: str
) -> None:
    path = finished_with(cutting, "authors", "published_at", role=role, joins=True)

    page = markup(cutting, path)
    given = [cutting.world.browser.get(path + more).status_code for more in ("/copy", "/card.docx")]

    is_coach = role == "coach"
    assert given == ([200, 200] if is_coach else [403, 403])
    said = words(page)
    assert ("data-tub-cite-gap" in page, "Don't guess." in said) == (is_coach, is_coach)
    assert ("Copy card" in page, "Download .docx" in page) == (is_coach, is_coach)
    assert UNFINISHED_FIRST in said and said.count(LOOK) == 2 and "[ADD AUTHOR] [ADD YEAR]" in said


def test_a_cut_with_a_gap_still_names_the_other_parts_of_its_cite_to_check(cutting: OpenCutting) -> None:
    """Credentials are never a gap: they show, and are named, as they are on a card with none."""
    written = CitationField[str](value="Keeper of stone", source=CitationFieldSource.MODEL, raw="its bio")
    card = guessing("published_at")
    card = card.evolve(citation=card.citation.evolve(author_credentials=written))

    said = words(markup(cutting, finished(cutting, card, cite_gaps=("published_at",))))

    assert "(Keeper of stone)" in said
    assert "Check the author's credentials" in said and "Check the author and" not in said


def test_a_cut_record_from_before_gaps_were_marked_opens_as_it_did(cutting: OpenCutting) -> None:
    """It names no gap, so an UNVERIFIED card under it is one nobody may be shown."""
    path = finished(cutting, guessing("published_at"))

    said = words(markup(cutting, path))

    assert "The card is no longer available. Cut it again." in said and "[ADD" not in said
    assert "Card ready, cite not finished" not in words(markup(cutting, "/cut"))
