"""The cite eval's report: scores and sources per card, field means, and no text (v1-e09-t20).

The runs are the invented world's (`invented_pages.py`); each card's scores are worked out by hand in
`test_cite_runner.py`:

| card | author | date | title | publication | quals | cite score |
|---|---|---|---|---|---|---|
| ld-901 (dev) | 1 | 1 | 1 | 1 | 1 | 1 |
| pf-901 (dev) | 1 | 1 | 1 | 1 | 0 | 0.8 |
| policy-901+902 (held-out) | 1 | 1 | 0.75 | 1 | none | 0.9375 |
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from tests.evals.card_spans.corpus import group_cases, read_corpus
from tests.evals.card_spans.split import read_split
from tests.evals.cites.gold import read_gold
from tests.evals.cites.invented_pages import PAGES, InventedWorld, build_invented_world, run
from tests.evals.cites.report import REPORT_FORMAT, build_report, card_row, detail_row, summarize
from tests.evals.cites.runner import CachedDoiMetadata, CiteRun, citation_service, cite_groups

from debate_core.integrations.crossref_doi import InMemoryDoiCache
from debate_core.integrations.page_metadata import PageMetadata


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path)


@pytest.fixture
def runs(world: InventedWorld) -> list[CiteRun]:
    return run(
        cite_groups(
            group_cases(read_corpus(world.fixtures)),
            read_split(world.split_file),
            read_gold(world.gold_file),
            snapshot_folder=world.snapshots,
            make_service=citation_service(CachedDoiMetadata(InMemoryDoiCache()), PageMetadata()),
        )
    )


def page_words() -> set[str]:
    """Every word of five letters or more, lower-cased, in the invented pages' text and gold values."""
    words: set[str] = set()
    for page in PAGES:
        gold = page.gold
        values = [*gold["authors"], gold["title"], *gold["publication"]]
        values += [wording for key in gold["quals_keys"] for wording in key]
        text = " ".join([page.text, *values]).lower()
        words |= {word for word in "".join(c if c.isalpha() else " " for c in text).split() if len(word) >= 5}
    return words


def test_a_card_row_holds_its_scores_and_each_fields_source_and_nothing_else(runs: list[CiteRun]) -> None:
    row = card_row(runs[1])
    assert row["case_ids"] == ["pf-901"]
    assert (row["split"], row["crossref"]) == ("dev", "failed")
    assert row["scores"] == runs[1].scores.as_json()
    assert row["fields"] == {
        "author": {"source": "meta_tag", "verified": True},
        "date": {"source": "heuristic", "verified": False},
        "title": {"source": "opengraph", "verified": True},
        "publication": {"source": "opengraph", "verified": True},
        "quals": {"source": "missing", "verified": False},
    }


def test_the_summary_is_each_fields_mean_and_the_mean_of_those(runs: list[CiteRun]) -> None:
    summary = summarize([card_row(cite_run) for cite_run in runs])
    # quals over the two cards whose gold has them: (1 + 0) / 2. Cite: (1 + 1 + 11/12 + 1 + 1/2) / 5.
    assert summary == {
        "cards": 3,
        "fields": {
            "author": 1.0,
            "date": 1.0,
            "title": pytest.approx(11 / 12),
            "publication": 1.0,
            "quals": 0.5,
        },
        "cite_score": pytest.approx((1 + 1 + 11 / 12 + 1 + 0.5) / 5),
        "first_author": 3,
        "title_exact": 2,
        "quals_scored": 2,
        "quals_present": 1,
        "integrity": {"model_verified": 0, "model_unnamed": 0, "quals_unstated": 0},
    }


def test_a_report_summarizes_all_its_cards_and_each_split_apart(runs: list[CiteRun]) -> None:
    report = build_report(runs, arm="baseline", split="all", facts={"commit": "abc1234"})
    assert report["format"] == REPORT_FORMAT
    assert report["run"] == {"arm": "baseline", "split": "all", "commit": "abc1234"}
    assert [row["case_ids"] for row in report["cards"]] == [
        ["ld-901"],
        ["pf-901"],
        ["policy-901", "policy-902"],
    ]
    assert report["summary"]["cite_score"] == pytest.approx((1 + 1 + 11 / 12 + 1 + 0.5) / 5)
    # dev: ld and pf, (1 + 1 + 1 + 1 + 1/2) / 5; held-out: the policy card alone, no quals.
    assert report["by_split"]["dev"]["cite_score"] == pytest.approx(0.9)
    assert report["by_split"]["held-out"]["cite_score"] == pytest.approx(0.9375)
    assert report["by_split"]["held-out"]["fields"]["quals"] is None
    assert set(report["by_split"]) == {"dev", "held-out"}


def test_a_report_holds_no_word_of_any_page_or_gold(runs: list[CiteRun]) -> None:
    report = json.dumps(build_report(runs, arm="baseline", split="all")).lower()
    assert len(page_words()) > 40
    assert sorted(word for word in page_words() if word in report) == []


def test_the_local_detail_row_holds_the_values_beside_the_scores(runs: list[CiteRun]) -> None:
    row = detail_row(runs[0])
    assert row["case_ids"] == ["ld-901"]
    assert row["cite"] == {
        "author": ["Dana Whitfield"],
        "date": "2025-03-14",
        "date_precision": "day",
        "title": "Orchard Subsidies Lift Valley Jobs",
        "publication": "Valley Courier",
        "quals": "Dana Whitfield is the agriculture reporter for the Valley Courier.",
    }
    assert row["gold"]["title"] == "Orchard Subsidies Lift Valley Jobs"
    assert row["scores"] == runs[0].scores.as_json()
    assert row["raw"]["quals"] is not None
