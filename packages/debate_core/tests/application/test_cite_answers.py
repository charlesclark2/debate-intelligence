"""What a person may answer for a gap in a web card's cite, and the cite it makes (`v1-e42-t27`).

Every name, title and organization is made up.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from debate_core.application.cite_answers import (
    MAX_AUTHORS,
    AnswerProblem,
    AnswersRefused,
    CiteAnswers,
    GapAnswer,
    StatedDate,
    answers_from,
)
from debate_core.application.cite_gaps import GAP_MARKS
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.domain import CitationField, CitationFieldSource, VerificationStatus
from debate_core.evidence.manifest import SnapshotReference
from debate_core.testing.builders import build_card, build_citation, build_source_snapshot

TODAY = date(2026, 12, 28)
ALL_FOUR = tuple(GAP_MARKS)
SNAPSHOT = SnapshotReference.of(build_source_snapshot())


def stated[T](value: T) -> CitationField[T]:
    return CitationField[T](value=value, source=CitationFieldSource.JSON_LD)


def cite_with(typed: dict[str, str], *gaps: str) -> FinishedCard:
    """The card of a page that states the parts `gaps` leaves out, with `typed` for the rest."""

    whole = build_citation(verified=True).evolve(
        authors=stated(("Orrin Vane",)),
        author_credentials=CitationField[str](),
        title=stated("Silt and Stone"),
        publication=stated("Harbor Tides"),
        published_at=stated(datetime(2026, 9, 14, tzinfo=UTC)),
        canonical_url=stated("https://harbor.example/a"),
        accessed_at=CitationField[datetime](),
    )
    card = build_card(citation=whole, verification_status=VerificationStatus.UNVERIFIED)
    answers = CiteAnswers(answers_from(typed, gaps, today=TODAY), datetime(2026, 12, 28, tzinfo=UTC))
    return FinishedCard.of(card, SNAPSHOT, cite_gaps=gaps, answers=answers)


@pytest.mark.parametrize(
    ("typed", "gaps", "short", "full"),
    [
        (
            {"authors": "Mara Quell"},
            ("authors",),
            "Quell 26",
            'Mara Quell; "Silt and Stone"; Harbor Tides; September 14, 2026; https://harbor.example/a; '
            "author added by hand, not confirmed",
        ),
        (
            {"authors": " Mara  Quell ; Ivo Reed;Una Marsh; "},
            ("authors",),
            "Quell et al. 26",
            'Mara Quell, Ivo Reed, and Una Marsh; "Silt and Stone"; Harbor Tides; September 14, 2026; '
            "https://harbor.example/a; author added by hand, not confirmed",
        ),
        (
            {"authors": "Bureau of Tides, Silt and Sand", "organization": "yes"},
            ("authors",),
            "Bureau of Tides, Silt and Sand 26",
            'Bureau of Tides, Silt and Sand; "Silt and Stone"; Harbor Tides; September 14, 2026; '
            "https://harbor.example/a; author added by hand, not confirmed",
        ),
        (
            {"no_author": "yes"},
            ("authors",),
            "Harbor Tides 26",
            'no author given; "Silt and Stone"; Harbor Tides; September 14, 2026; https://harbor.example/a',
        ),
        (
            {"title": "<b>Gusts</b> & \u00ad\u201cslate\u201d"},
            ("title",),
            "Vane 26",
            'Orrin Vane; "<b>Gusts</b> & \u201cslate\u201d"; Harbor Tides; September 14, 2026; '
            "https://harbor.example/a; title added by hand, not confirmed",
        ),
        (
            {"publication": "The Slate Bugle"},
            ("publication",),
            "Vane 26",
            'Orrin Vane; "Silt and Stone"; The Slate Bugle; September 14, 2026; https://harbor.example/a; '
            "publication added by hand, not confirmed",
        ),
        (
            {"year": "2019"},
            ("published_at",),
            "Vane 19",
            'Orrin Vane; "Silt and Stone"; Harbor Tides; 2019; https://harbor.example/a; '
            "date added by hand, not confirmed",
        ),
        (
            {"year": "2019", "month": "3"},
            ("published_at",),
            "Vane 19",
            'Orrin Vane; "Silt and Stone"; Harbor Tides; March 2019; https://harbor.example/a; '
            "date added by hand, not confirmed",
        ),
        (
            {"year": "2026", "month": "12", "day": "28"},
            ("published_at",),
            "Vane 26",
            'Orrin Vane; "Silt and Stone"; Harbor Tides; December 28, 2026; https://harbor.example/a; '
            "date added by hand, not confirmed",
        ),
        (
            {"no_date": "yes"},
            ("published_at",),
            "Vane ND",
            'Orrin Vane; "Silt and Stone"; Harbor Tides; no date; https://harbor.example/a',
        ),
        (
            {"authors": "Mara Quell", "title": "Gusts", "publication": "The Slate Bugle", "no_date": "yes"},
            ALL_FOUR,
            "Quell ND",
            'Mara Quell; "Gusts"; The Slate Bugle; no date; https://harbor.example/a; '
            "author, title and publication added by hand, not confirmed",
        ),
    ],
    ids=[
        "one-author",
        "three-authors",
        "an-organization",
        "no-author",
        "a-title-with-markup",
        "publication",
        "a-year",
        "a-month",
        "today",
        "no-date",
        "all-four",
    ],
)
def test_an_answer_stands_where_its_mark_was_in_a_cut_cards_cite(
    typed: dict[str, str], gaps: tuple[str, ...], short: str, full: str
) -> None:
    card = cite_with(typed, *gaps)

    assert (card.short_cite, card.cite) == (short, f"{short} [{full}]")
    assert "erified" not in card.cite and not set(gaps) & set(card.unconfirmed)


MISSING, NOT_A_DATE = AnswerProblem.MISSING, AnswerProblem.NOT_A_DATE
BOTH, NOT_USABLE = AnswerProblem.BOTH, AnswerProblem.NOT_USABLE
PART = {"year": "published_at"}


@pytest.mark.parametrize(
    ("typed", "problems"),
    [
        ({}, {"authors": MISSING, "title": MISSING, "publication": MISSING, "published_at": MISSING}),
        ({"authors": " ; ;"}, {"authors": MISSING}),
        ({"organization": "yes"}, {"authors": MISSING}),
        ({"title": " \u200b\u00ad "}, {"title": MISSING}),
        ({"month": "3", "day": "1"}, {"published_at": MISSING}),
        ({"year": "2019", "month": "2", "day": "30"}, {"published_at": NOT_A_DATE}),
        ({"year": "2019", "day": "3"}, {"published_at": NOT_A_DATE}),
        ({"year": "19"}, {"published_at": NOT_A_DATE}),
        ({"year": "\u0662\u0660\u0661\u0669"}, {"published_at": NOT_A_DATE}),
        ({"year": "2026", "month": "13"}, {"published_at": NOT_A_DATE}),
        ({"year": "2026", "month": "12", "day": "29"}, {"published_at": NOT_A_DATE}),
        ({"year": "2027"}, {"published_at": NOT_A_DATE}),
        ({"authors": "Mara Quell", "no_author": "yes"}, {"authors": BOTH}),
        ({"day": "3", "no_date": "yes"}, {"published_at": BOTH}),
        ({"authors": "Mara\x07 Quell"}, {"authors": NOT_USABLE}),
        ({"title": "Gusts\nOver Slate"}, {"title": NOT_USABLE}),
        ({"authors": "a" * 1_001}, {"authors": NOT_USABLE}),
        ({"title": "a" * 501}, {"title": NOT_USABLE}),
        ({"publication": "a" * 201}, {"publication": NOT_USABLE}),
        ({"authors": "Al;" * (MAX_AUTHORS + 1)}, {"authors": NOT_USABLE}),
    ],
)
def test_what_a_cut_cards_cite_may_not_say_is_refused_by_part_without_its_words(
    typed: dict[str, str], problems: dict[str, AnswerProblem]
) -> None:
    good = {"authors": "Una Marsh", "title": "Gusts", "publication": "Bugle", "year": "2019"}
    others = {name: value for name, value in good.items() if PART.get(name, name) not in problems}

    with pytest.raises(AnswersRefused) as refused:
        answers_from({**others, **typed}, ALL_FOUR, today=TODAY)

    assert dict(refused.value.problems) == problems
    assert not any(value in str(refused.value) for value in typed.values() if len(value) > 3)


@pytest.mark.parametrize(
    ("part", "value", "is_organization"),
    [
        ("title", None, False),
        ("publication", None, False),
        ("canonical_url", "https://harbor.example/b", False),
        ("authors", (), False),
        ("authors", ("Mara\nQuell",), False),
        ("authors", "Mara Quell", False),
        ("published_at", "2019", False),
        ("title", "Gusts", True),
    ],
)
def test_no_answer_to_a_gap_in_a_cut_cards_cite_can_be_made_that_the_form_would_refuse(
    part: str, value: tuple[str, ...] | str | None, is_organization: bool
) -> None:
    with pytest.raises(ValueError, match="not an answer"):
        GapAnswer(part, value, is_organization)


def test_the_repr_of_the_answers_in_a_cut_job_leaves_out_what_was_typed() -> None:
    answers = CiteAnswers(
        (GapAnswer("authors", ("Mara Quell",)), GapAnswer("published_at", StatedDate(1987))),
        datetime(2026, 12, 28, tzinfo=UTC),
    )

    assert "Quell" not in repr(answers) and "1987" not in repr(answers)
