"""The golden set's digest: what moves it, what does not, and which version the committed corpus is
(v1-e09-t18, the PM's ruling Q7 of 2026-12-22; v1-e09-t37 uses the same one)."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from tests.evals.card_spans.corpus import FIXTURES_DIR, GoldenCase, read_corpus
from tests.evals.card_spans.golden_set import (
    GOLDEN_SETS,
    golden_set_digest,
    golden_set_name,
    golden_set_of,
)
from tests.evals.card_spans.metrics import CoachMarks, snapshots

ARTICLE = "a" * 64


def _case(
    case_id: str = "ld-901", *, need: str = "Boats sink", article: str = ARTICLE, **marks: Any
) -> GoldenCase:
    record = snapshots.SnapshotRecord(
        url="https://invented.example/boats",
        canonical_url="https://invented.example/boats",
        final_url=None,
        fetched_on="2026-12-01",
        access_status="ACCESSIBLE",
        provenance_mode="PUBLISHER_RETRIEVED",
        raw_sha256="b" * 64,
        raw_byte_size=10,
        normalized_text_sha256=article,
        normalized_document_sha256="c" * 64,
        normalizer_version="v",
        extractor_version="e",
        content_type="text/html",
        paragraph_count=1,
    )
    coach = {"segments": ((0, 90),), "underline": ((4, 20), (30, 41)), "highlight": ((4, 9),), **marks}
    return GoldenCase(
        case_id=case_id,
        event="LD",
        source_type="news",
        research_need=need,
        record=record,
        coach=CoachMarks(**coach),
        cite={},
        folder=Path("unread"),
    )


OTHER = _case("pf-901", need="Ports close", article="d" * 64)


def test_the_digest_is_the_sha_256_of_the_cards_written_out_here() -> None:
    """The definition, spelled out: a change to it fails here even when every other test still agrees."""
    boats = (
        f'{{"article": "{ARTICLE}", "selection": [[0, 90]], "tag": "Boats sink", '
        '"underline": [[4, 20], [30, 41]]}'
    )
    ports = (
        f'{{"article": "{"d" * 64}", "selection": [[0, 90]], "tag": "Ports close", '
        '"underline": [[4, 20], [30, 41]]}'
    )

    assert golden_set_digest([OTHER, _case()]) == hashlib.sha256(f"{boats}\n{ports}".encode()).hexdigest()


@pytest.mark.parametrize(
    "changed",
    [
        pytest.param(_case(need="Boats float"), id="the-tag"),
        pytest.param(_case(article="e" * 64), id="the-article"),
        pytest.param(_case(segments=((0, 89),)), id="the-selection"),
        pytest.param(_case(underline=((4, 20), (30, 42))), id="the-underlining"),
        pytest.param(_case(underline=((4, 20),)), id="less-underlining"),
    ],
)
def test_a_change_to_what_is_scored_is_another_set(changed: GoldenCase) -> None:
    assert golden_set_digest([changed, OTHER]) != golden_set_digest([_case(), OTHER])


def test_a_card_added_or_taken_out_is_another_set() -> None:
    assert len({golden_set_digest(cases) for cases in ([_case()], [OTHER], [_case(), OTHER])}) == 3


@pytest.mark.parametrize(
    "same",
    [
        pytest.param(_case("ld-999"), id="the-case-id"),
        pytest.param(_case(highlight=()), id="the-highlighting"),
        pytest.param(_case(underline=((30, 41), (4, 12), (12, 20))), id="one-underline-in-two-pieces"),
        pytest.param(
            replace(_case(), event="PF", source_type="book", cite={"x": "y"}), id="stratum-and-cite"
        ),
    ],
)
def test_a_change_to_what_is_not_scored_is_the_same_set(same: GoldenCase) -> None:
    assert golden_set_digest([same, OTHER]) == golden_set_digest([_case(), OTHER])


def test_two_cases_that_are_one_card_count_once_and_order_does_not_matter() -> None:
    assert golden_set_digest([_case("ld-902"), OTHER, _case()]) == golden_set_digest([_case(), OTHER])


def test_the_committed_corpus_is_the_last_version_listed() -> None:
    """Fails when a golden card changes: list the new digest as the next version, never over an old one."""
    last = max(GOLDEN_SETS)

    assert golden_set_digest(read_corpus(FIXTURES_DIR)) == GOLDEN_SETS[last]
    assert sorted(GOLDEN_SETS) == list(range(1, last + 1))


def test_version_1_is_the_set_every_report_before_v1_e09_t18_was_scored_on() -> None:
    """Pinned: later versions are added beside it."""
    assert GOLDEN_SETS[1] == "3a516d973ae20056ff3eafdbfcb50dcb9ba3dd2a0ebe1b54eb292a9691ff6bd0"


def test_a_report_that_names_no_set_counts_as_version_1() -> None:
    assert golden_set_of({"run": {}}) == GOLDEN_SETS[1]
    assert golden_set_of({"run": {"golden_set": "f" * 64}}) == "f" * 64
    assert golden_set_name(GOLDEN_SETS[1]) == "version 1"
    assert golden_set_name("f" * 64) == "an unlisted set (ffffffffffff)"
