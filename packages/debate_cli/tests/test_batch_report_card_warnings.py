"""When a card is long, and what an auto-cut table says under it (`v1-e09-t57`), on hand-built cuts.

The commands' own tests show the warnings end to end.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest

from debate_cli.output import TableSpec
from debate_cli.presenters import card_notes
from debate_cli.presenters.batch_report_presenter import AutoCutFiles, batch_report_table, entry_json
from debate_core.application.batch_cut_service import (
    BatchEntry,
    BatchEntryStatus,
    BatchReport,
    BatchStopReason,
)
from debate_core.application.card_types import CutResult, NeedShortfall
from debate_core.domain import AccessStatus, Citation, CitationField, DatedCredential
from debate_core.domain.enums import CitationFieldSource
from debate_core.evidence.selection_contract import NeedAlignment

from .cards_with_warnings import EVERY_WARNING, WARNING_LINES, unverified_cut

COLUMNS: Final = ("Rank", "URL", "Access", "Card", "Reasons", "Cost")


def cut_entry(rank: int, result: CutResult) -> BatchEntry:
    return BatchEntry(
        rank=rank,
        url=f"https://www.example.org/{rank}",
        title=f"Result [bold]\n{rank}",
        status=BatchEntryStatus.CUT,
        card_status=result.card.verification_status,
        access_status=AccessStatus.ACCESSIBLE,
        fetched=True,
        result=result,
    )


def table_of(*entries: BatchEntry) -> TableSpec:
    report = BatchReport(wanted=2, entries=entries, stop_reason=BatchStopReason.CANDIDATES_EXHAUSTED)
    files = AutoCutFiles(report=Path("bundle.report.json"))
    return batch_report_table(report, ["Providers: COMPLETE"], "Link", files, replay_is_the_default=False)


def test_batch_report_says_which_unverified_card_to_check_and_nothing_of_a_card_with_no_warning() -> None:
    quiet = cut_entry(2, unverified_cut("A short card.", authors_past_the_credentials_limit=5))
    warned = cut_entry(1, unverified_cut("word " * 751, **EVERY_WARNING))

    table = table_of(warned, quiet)
    heading, *said = table.lines_below[: 1 + len(WARNING_LINES)]

    assert table.columns == (*COLUMNS, "Check")
    assert [row[-1] for row in table.rows] == ["see below", ""]
    assert heading == "Check card 1, \u201cResult [bold] 1\u201d:"
    assert all(line.startswith(start) for line, start in zip(said, WARNING_LINES, strict=True))
    assert table.lines_below[len(said) + 1] == "Providers: COMPLETE", "the second card adds no line"
    alone = table_of(quiet)
    assert (alone.columns, alone.lines_below[0]) == (COLUMNS, "Providers: COMPLETE")
    assert list(entry_json(quiet))[-1] == "cost_usd", "how many authors there are is no warning"


@pytest.mark.parametrize(
    ("words", "joined", "fields", "said"),
    [
        (750, 0, {}, []),
        (750, 3000, {}, []),
        (750, 3001, {"characters_joined": 3001}, ["3001 characters"]),
        (751, 0, {"card_words": 751}, ["751 words"]),
        (751, 1500, {"card_words": 751, "characters_joined": 1500}, ["751 words", "1500 characters"]),
    ],
)
def test_batch_report_and_cut_warn_once_of_a_card_over_750_words_or_a_long_join(
    words: int, joined: int, fields: dict[str, int], said: list[str]
) -> None:
    result = unverified_cut("word " * words, characters_joined=joined)

    notes = card_notes.card_notes(result)

    assert [note.label for note in notes] == (["Long cut"] if said else [])
    assert all(number in notes[0].words for number in said)
    assert ("lie between the passages" in "".join(note.words for note in notes)) is (
        "characters_joined" in fields
    )
    assert card_notes.card_note_fields(result) == fields


def test_batch_report_and_cut_count_a_card_s_words_as_they_are_read() -> None:
    """A dash or an ellipsis alone is no word, and a dash between two words does not make them one."""
    ten = "The plan \u2014 a well-known one \u2014 costs $5.3\nbillion--or\u2014more \u2026 "

    exactly, over = (unverified_cut(ten * 75 + extra) for extra in ("", "Yes."))

    assert card_notes.card_note_fields(exactly) == {}
    assert card_notes.card_note_fields(over) == {"card_words": 751}


def test_batch_report_keeps_a_name_a_need_and_a_tag_with_a_line_break_and_a_colour_code_on_one_line() -> None:
    """A page can put either in a title or a name, and a model in a tag. The JSON keeps the name as it is."""
    raw = "Dana\n\x1b[31mWhitfield"
    short = NeedShortfall(NeedAlignment.PARTIAL, raw)
    result = unverified_cut("Short.", authors_without_credentials=(raw,), need_shortfall=short)
    result = replace(result, card=result.card.evolve(tag=raw))
    entry = replace(cut_entry(1, result), title=raw)

    heading, need, credentials, *_ = table_of(entry).lines_below

    name = "Dana [31mWhitfield"
    assert heading == f"Check card 1, \u201c{name}\u201d:"
    assert need.endswith(f"You asked for: \u201c{name}\u201d. The card's tag: \u201c{name}\u201d.")
    assert credentials.startswith(f"  Credentials: none were found for {name}: no page")
    assert entry_json(entry)["authors_without_credentials"] == [raw]


@pytest.mark.parametrize(
    ("dated", "published", "said", "fields"),
    [
        pytest.param(
            {"author": "Mara Quell"},
            None,
            "Mara Quell's role has no year, because the article gives no date. Check whether it is current.",
            {"credentials_undated": ["Mara Quell"]},
            id="no date",
        ),
        pytest.param(
            {"author": "Mara Quell", "undated": True},
            2018,
            "Mara Quell's role has no year, because the article's page shows a different bio. Check whether "
            "it is current.",
            {"credentials_undated": ["Mara Quell"]},
            id="another bio on the page",
        ),
        pytest.param(
            {},
            2018,
            "The authors' roles are as of 2018. Check whether they are current.",
            {"credentials_as_of": [{"author": None, "year": 2018}]},
            id="several authors",
        ),
    ],
)
def test_a_role_nobody_can_date_says_why_and_several_authors_share_one_line(
    dated: dict[str, Any], published: int | None, said: str, fields: dict[str, Any]
) -> None:
    source = CitationFieldSource.META_TAG
    citation = Citation(
        author_credentials=CitationField(value="editor", source=source),
        credentials_dated=(DatedCredential(credentials="editor", **dated),),
        published_at=CitationField(value=datetime(published, 1, 2, tzinfo=UTC), source=source)
        if published
        else CitationField(),
        accessed_at=CitationField(value=datetime(2026, 12, 30, tzinfo=UTC), source=source),
    )
    result = unverified_cut("Short.")
    result = replace(result, card=result.card.evolve(citation=citation))

    assert [(note.label, note.words) for note in card_notes.card_warnings(result)] == [("Credentials", said)]
    assert card_notes.card_warning_fields(result) == fields
