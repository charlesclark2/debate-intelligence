"""Each golden card's cite, resolved by the platform's own `CitationService` and scored (v1-e09-t20).

The invented world (`invented_pages.py`) is four cases on three pages in the real corpus's layout, under
`tmp_path`. Each card's cite is resolved as `cut` resolves one, from its snapshot copy, and scored
against its gold. The scores below are worked out by hand from the invented pages.
"""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.corpus import SetupError, group_cases, read_corpus
from tests.evals.card_spans.split import read_split
from tests.evals.cites.gold import read_gold
from tests.evals.cites.invented_pages import PF_DOI, InventedWorld, build_invented_world, run
from tests.evals.cites.runner import CachedDoiMetadata, CiteRun, citation_service, cite_groups

from debate_core.application.citation_service import CrossrefOutcome
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.ports.doi_metadata import DoiAuthor, DoiDate, DoiWork
from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.crossref_doi import InMemoryDoiCache
from debate_core.integrations.page_metadata import PageMetadata

HTMLDATE: Final = f"htmldate {version('htmldate')}"


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path)


def cite_world(world: InventedWorld, cache: InMemoryDoiCache | None = None) -> list[CiteRun]:
    groups = group_cases(read_corpus(world.fixtures))
    return run(
        cite_groups(
            groups,
            read_split(world.split_file),
            read_gold(world.gold_file),
            snapshot_folder=world.snapshots,
            make_service=citation_service(CachedDoiMetadata(cache or InMemoryDoiCache()), PageMetadata()),
        )
    )


def scores(cite_run: CiteRun) -> dict[str, Any]:
    return cite_run.scores.as_json()


def test_each_card_is_cited_once_from_its_snapshot_in_its_split(world: InventedWorld) -> None:
    runs = cite_world(world)
    assert [(cite_run.group.case_ids, cite_run.split) for cite_run in runs] == [
        (("ld-901",), "dev"),
        (("pf-901",), "dev"),
        (("policy-901", "policy-902"), "held-out"),
    ]


def test_a_page_whose_json_ld_states_everything_scores_in_full(world: InventedWorld) -> None:
    ld = scores(cite_world(world)[0])
    # The bio paragraph names the author in full, so it is the quals, verbatim: 10 folded words.
    assert ld == {
        "author": 1.0,
        "first_author": True,
        "date": 1.0,
        "title": 1.0,
        "title_exact": True,
        "publication": 1.0,
        "quals": 1.0,
        "quals_present": True,
        "quals_words": 10,
        "cite_score": 1.0,
        "integrity": {"model_verified": 0, "model_unnamed": 0, "quals_unstated": 0},
    }


def test_a_think_tank_page_takes_htmldates_day_and_has_no_quals(world: InventedWorld) -> None:
    pf_run = cite_world(world)[1]
    # The page's only day is in an element htmldate reads, which falls in the gold's month; "Senior
    # Fellow" after the byline is not a bio: author 1, date 1, title 1 (og:title), publication 1
    # (og:site_name), quals 0 -> 4 / 5.
    date = pf_run.resolution.citation.published_at
    assert (date.source, date.verified, date.raw) == (
        CitationFieldSource.HEURISTIC,
        False,
        f"{HTMLDATE}: 2024-06-03",
    )
    assert scores(pf_run) == {
        "author": 1.0,
        "first_author": True,
        "date": 1.0,
        "title": 1.0,
        "title_exact": True,
        "publication": 1.0,
        "quals": 0.0,
        "quals_present": False,
        "quals_words": None,
        "cite_score": pytest.approx(0.8),
        "integrity": {"model_verified": 0, "model_unnamed": 0, "quals_unstated": 0},
    }
    # The DOI is not in the local cache: the lookup fails offline and the page's metadata stands.
    assert (pf_run.resolution.doi, pf_run.resolution.crossref) == (PF_DOI, CrossrefOutcome.FAILED)


def test_an_organizations_report_is_scored_without_quals(world: InventedWorld) -> None:
    policy = scores(cite_world(world)[2])
    # Gold title "Seawall Funding Gaps: A Review", 5 words; the page's 3: P 1, R 3/5, F1 0.75.
    # A day that falls in the gold's month counts in full. No quals keys: (1 + 1 + 0.75 + 1) / 4.
    assert (policy["author"], policy["first_author"], policy["date"]) == (1.0, True, 1.0)
    assert (policy["title"], policy["title_exact"]) == (pytest.approx(0.75), False)
    assert (policy["publication"], policy["quals"], policy["quals_present"]) == (1.0, None, False)
    assert policy["cite_score"] == pytest.approx(0.9375)


def test_a_cached_crossref_record_is_used_as_cut_would_use_it(world: InventedWorld) -> None:
    cache = InMemoryDoiCache()
    cache.put(
        PF_DOI,
        DoiWork(
            doi=PF_DOI,
            title="Harbor Dredging Costs and Benefits",
            container_title="Tidewater Review",
            authors=(DoiAuthor(given="Rafael", family="Ortiz"),),
            dates=(DoiDate(kind="published", year=2024, month=6, day=3),),
        ),
    )
    pf_run = cite_world(world, cache)[1]
    assert pf_run.resolution.crossref is CrossrefOutcome.FOUND
    # Crossref's date falls in the gold's month; its title has 5 words to the gold's 3 (F1 0.75);
    # its container title is not one of the gold's publications.
    assert (scores(pf_run)["date"], scores(pf_run)["title"], scores(pf_run)["publication"]) == (
        1.0,
        pytest.approx(0.75),
        0.0,
    )


def test_the_cache_only_source_answers_from_the_cache_and_never_fetches() -> None:
    cache = InMemoryDoiCache()
    work = DoiWork(doi=PF_DOI, title="Harbor Dredging Costs")
    cache.put(PF_DOI, work)
    source = CachedDoiMetadata(cache)
    assert run(source.lookup(PF_DOI)) == work
    with pytest.raises(ProviderUnavailable, match="not in the local cache"):
        run(source.lookup("10.5555/elsewhere"))


def test_a_missing_snapshot_copy_stops_the_run_naming_its_case(world: InventedWorld) -> None:
    for name in ("raw", "normalized.json"):
        (world.snapshots / "pf-901" / name).unlink()
    with pytest.raises(SetupError, match="pf-901"):
        cite_world(world)


def test_a_card_with_no_gold_stops_the_run_naming_its_case(world: InventedWorld) -> None:
    groups = group_cases(read_corpus(world.fixtures))
    gold = {case_id: entry for case_id, entry in read_gold(world.gold_file).items() if case_id != "pf-901"}
    with pytest.raises(SetupError, match="pf-901: no cite gold"):
        run(
            cite_groups(
                groups,
                read_split(world.split_file),
                gold,
                snapshot_folder=world.snapshots,
                make_service=citation_service(CachedDoiMetadata(InMemoryDoiCache()), PageMetadata()),
            )
        )
