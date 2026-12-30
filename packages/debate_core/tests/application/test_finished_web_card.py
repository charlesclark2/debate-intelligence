"""A web cut's verified card as its page, Copy card and nothing else read it (`v1-e42-t04`)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from tests.fixtures.card.card_world import REPOSITORY_ROOT

from debate_core.application.citation_service import format_cite
from debate_core.application.cut_jobs.finished_card import (
    CONDENSED_HALF_POINTS,
    HIGHLIGHT_COLOR,
    OMISSION_MARKER,
    READ_HALF_POINTS,
    FinishedCard,
)
from debate_core.domain import (
    CardOmission,
    Citation,
    CitationField,
    DatedCredential,
    Interpolation,
    SpanStyle,
)
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.domain.evidence_search import CardRun
from debate_core.domain.style_profile import RunEmphasis
from debate_core.evidence.card_rendering import CITE_FIELD_LABELS, cite_marks
from debate_core.evidence.format_profile import load_format_profiles
from debate_core.evidence.manifest import SnapshotReference
from debate_core.testing.builders import (
    build_card,
    build_card_span,
    build_citation,
    build_source_snapshot,
)
from debate_core.testing.fakes.clock_and_ids import FAKE_EPOCH

SNAPSHOT = SnapshotReference.of(build_source_snapshot())


def test_a_web_card_keeps_every_character_of_its_evidence_with_its_marks() -> None:
    text = "Zephyr winds raise granite costs.\nQuarries close early."
    card = build_card(
        evidence_text=text,
        evidence_end_offset=len(text),
        spans=(
            build_card_span(start_offset=0, end_offset=18),
            build_card_span(
                span_id="01J" + "1" * 23,
                start_offset=7,
                end_offset=12,
                style=SpanStyle.HIGHLIGHT,
                purpose=None,
            ),
        ),
    )

    finished = FinishedCard.of(card, SNAPSHOT)

    under, lit = RunEmphasis.UNDERLINE, RunEmphasis.HIGHLIGHT
    assert finished.runs == (
        CardRun("Zephyr ", (under,), (), (22,)),
        CardRun("winds", (under, lit), ("cyan",), (22,)),
        CardRun(" raise", (under,), (), (22,)),
        CardRun(" granite costs.\nQuarries close early.", (), (), (16,)),
    )
    assert finished.text == text


def test_a_web_card_shows_its_own_cut_and_a_debaters_added_word_as_the_word_file_does() -> None:
    card = build_card(
        evidence_text="Zephyr winds raise costs",
        evidence_end_offset=40,
        omitted_ranges=(CardOmission(start_offset=12, end_offset=28),),
    ).evolve(interpolations=(Interpolation(anchor=13, text="often"),))

    assert FinishedCard.of(card, SNAPSHOT).text == f"Zephyr winds{OMISSION_MARKER} [often]raise costs"


def test_a_web_cards_words_are_counted_as_the_command_line_counts_them() -> None:
    """The quotation's own words: "policy\u2014which" is two, and an added word is none."""
    text = "Zephyr policy\u2014which is well-known and raises costs"
    card = build_card(
        evidence_text=text,
        evidence_end_offset=len(text) + 9,
        omitted_ranges=(CardOmission(start_offset=6, end_offset=15),),
    ).evolve(interpolations=(Interpolation(anchor=0, text="very often"),))

    assert FinishedCard.of(card, SNAPSHOT).words == 8


def test_a_web_cards_look_is_the_team_formats() -> None:
    """The tub's image holds no format profile, so its values are written beside the code that uses them."""
    team = load_format_profiles(REPOSITORY_ROOT / "config" / "format_profiles")["team-default"].profile

    assert (
        team.evidence_base_half_points,
        team.condensed_half_points,
        team.highlight_color,
        team.omission_marker,
    ) == (READ_HALF_POINTS, CONDENSED_HALF_POINTS, HIGHLIGHT_COLOR, OMISSION_MARKER)


def stated[ValueT](value: ValueT) -> CitationField[ValueT]:
    return CitationField[ValueT](value=value, source=CitationFieldSource.META_TAG, verified=True)


def test_a_web_card_gives_an_old_role_its_year() -> None:
    citation = Citation(
        authors=stated(("Ada Quarry",)),
        author_credentials=stated("mason"),
        credentials_dated=(DatedCredential(credentials="mason", author="Ada Quarry"),),
        published_at=stated(datetime(2018, 3, 4, tzinfo=UTC)),
        accessed_at=stated(datetime(2026, 12, 30, tzinfo=UTC)),
    )
    assert (
        "[Ada Quarry, mason (as of 2018); " in FinishedCard.of(build_card(citation=citation), SNAPSHOT).cite
    )


def test_a_web_card_says_which_article_it_came_from() -> None:
    citation = Citation(
        authors=stated(("Ada Quarry", "Bo Slate")),
        title=stated("Winds and stone"),
        publication=stated("The Synthetic Gazette"),
        published_at=stated(datetime(2026, 3, 4, tzinfo=UTC)),
        canonical_url=stated("javascript:alert(1)"),
    )
    card = build_card(citation=citation)
    fetched = SNAPSHOT.model_copy(update={"retrieved_at": datetime(2026, 12, 27, 3, 0, tzinfo=UTC)})

    finished = FinishedCard.of(card, fetched)

    assert (finished.title, finished.publication) == ("Winds and stone", "The Synthetic Gazette")
    assert (finished.authors, finished.published) == ("Ada Quarry, Bo Slate", "March 4, 2026")
    assert finished.link == SNAPSHOT.canonical_url, "the address that was fetched, never one the page wrote"
    assert finished.fetched_on == date(2026, 12, 26), "Chicago's day"
    cite = format_cite(citation, provenance_mode=card.provenance_mode)
    assert (finished.short_cite, finished.cite) == (cite.short_cite, cite.full_cite)


@pytest.mark.parametrize(
    ("precision", "said"), [(DatePrecision.YEAR, "2026"), (DatePrecision.MONTH, "January 2026")]
)
def test_a_web_card_never_gives_its_article_a_day_nobody_stated(precision: DatePrecision, said: str) -> None:
    citation = Citation(
        published_at=stated(datetime(2026, 1, 1, tzinfo=UTC)), published_at_precision=precision
    )

    finished = FinishedCard.of(build_card(citation=citation), SNAPSHOT)

    assert (finished.published, finished.title, finished.authors) == (said, None, None)


@pytest.mark.parametrize(
    "citation",
    [
        pytest.param(
            build_citation(verified=True).evolve(accessed_at=stated(FAKE_EPOCH)), id="only-confirmed-fields"
        ),
        pytest.param(
            build_citation(verified=True).evolve(
                author_credentials=CitationField[str](
                    value="Professor of stone",
                    source=CitationFieldSource.MODEL,
                    raw="quals from the page's bio",
                )
            ),
            id="credentials-a-model-wrote",
        ),
        pytest.param(build_citation(), id="found-and-not-confirmed"),
        pytest.param(Citation(), id="nothing-found"),
    ],
)
def test_a_web_card_names_the_cite_fields_the_word_file_would_mark(citation: Citation) -> None:
    """One rule for both, so a mark the web's Word file stops carrying is said on the page (`v1-e42-t11`)."""
    finished = FinishedCard.of(build_card(citation=citation), SNAPSHOT)

    marks = tuple(f"[{CITE_FIELD_LABELS[name]} unverified]" for name in finished.unconfirmed)
    assert marks == cite_marks(citation)


def test_a_gap_in_a_web_cards_cite_leaves_nothing_of_its_part_even_when_the_card_still_holds_it() -> None:
    """An organization's name, whoever's credentials stood beside it, and a year alone (`v1-e42-t26`)."""
    citation = Citation(
        authors=CitationField[tuple[str, ...]](
            value=("Quarry Board",), source=CitationFieldSource.HEURISTIC, raw="Quarry Board"
        ),
        authors_are_organizations=True,
        author_credentials=CitationField[str](
            value="Keeper of the stones", source=CitationFieldSource.HEURISTIC, raw="Keeper of the stones"
        ),
        title=stated("Winds and stone"),
        publication=stated("The Synthetic Gazette"),
        published_at=CitationField[datetime](
            value=datetime(2019, 1, 1, tzinfo=UTC), source=CitationFieldSource.HEURISTIC, raw="c. 2019"
        ),
        published_at_precision=DatePrecision.YEAR,
        canonical_url=stated("https://example.org/a"),
    )
    card = build_card(citation=citation)

    finished = FinishedCard.of(card, SNAPSHOT, cite_gaps=("authors", "published_at"))

    assert (finished.short_cite, finished.cite) == (
        "[ADD AUTHOR] [ADD YEAR]",
        '[ADD AUTHOR] [ADD YEAR] [[ADD AUTHOR]; "Winds and stone"; The Synthetic Gazette; [ADD DATE]; '
        "https://example.org/a]",
    )
    assert (finished.authors, finished.published, finished.title) == (None, None, "Winds and stone")
    assert (finished.cite_gaps, finished.unconfirmed) == (("authors", "published_at"), ())

    only_the_date = FinishedCard.of(
        card.evolve(citation=citation.evolve(authors=stated(("Quarry Board",)))),
        SNAPSHOT,
        cite_gaps=("published_at",),
    )
    assert only_the_date.short_cite == "Quarry Board [ADD YEAR]"
    assert "Quarry Board (Keeper of the stones)" in only_the_date.cite, "credentials show as they did"


def test_a_web_cards_link_is_never_a_gap_in_its_cite() -> None:
    with pytest.raises(ValueError, match="only an author"):
        FinishedCard.of(build_card(), SNAPSHOT, cite_gaps=("canonical_url",))
