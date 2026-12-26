"""An invented golden corpus for the cite eval, built under `tmp_path` (v1-e09-t20).

What the operator's machine holds for the real corpus, in the same layout, with invented pages: four
cases on three pages, their snapshot copies as `golden_snapshots` writes them, a split and a cite gold
file. Each page states its cite in a different way, so each field of the metric is reached:

* `ld-901`, dev: a news page whose JSON-LD names everything, with an author bio. Today's cite is right
  in every field.
* `pf-901`, dev: a think-tank page with meta tags, OpenGraph, a byline that carries a job title, a DOI
  meta tag, a year and month in its URL and a day in an element only htmldate reads. Its date is
  htmldate's day, a heuristic; it has no quals (a job title after a byline is not a bio).
* `policy-901` and `policy-902`, held-out: one report page under two case IDs, as policy-002 and
  policy-016 are in the real corpus, written by an organization. The gold title is longer than the
  page's.

Every word here is invented. Nothing reads a path outside the repository or `tmp_path`.
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Coroutine, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import golden_snapshots as snapshots  # noqa: E402

from debate_core.application.snapshot_service import SnapshotService  # noqa: E402
from debate_core.domain import AccessStatus, ProvenanceMode  # noqa: E402
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator  # noqa: E402
from debate_core.testing.fakes.persistence import InMemorySnapshotStore  # noqa: E402

FETCHED_AT: Final = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
PF_DOI: Final = "10.5555/tidewater.2024.06"
"""The DOI the think-tank page's meta tag states; no invented cache holds it unless a test puts it."""


def run[ResultT](coroutine: Coroutine[Any, Any, ResultT]) -> ResultT:
    return asyncio.run(coroutine)


@dataclass(frozen=True)
class InventedPage:
    """One case: its page, the text the extractor would make of it, and the cite gold a coach wrote."""

    case_id: str
    event: str
    source_type: str
    need: str
    url: str
    html: str
    paragraphs: tuple[str, ...]
    gold: Mapping[str, Any]

    @property
    def text(self) -> str:
        return "\n\n".join(self.paragraphs)


_LD_PARAGRAPHS: Final = (
    "Regional officials released the orchard report on Monday.",
    "The subsidy program added twelve hundred seasonal jobs across the valley.",
)
LD_PAGE: Final = InventedPage(
    case_id="ld-901",
    event="LD",
    source_type="news",
    need="Orchard subsidies raise rural employment",
    url="https://courier.example/news/orchard-subsidies",
    html=(
        "<html><head><title>Orchard Subsidies Lift Valley Jobs - Valley Courier</title>"
        '<script type="application/ld+json">'
        + json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "NewsArticle",
                "headline": "Orchard Subsidies Lift Valley Jobs",
                "author": {"@type": "Person", "name": "Dana Whitfield"},
                "datePublished": "2025-03-14T09:00:00-05:00",
                "publisher": {"@type": "Organization", "name": "Valley Courier"},
            }
        )
        + "</script></head><body>"
        + "".join(f"<p>{paragraph}</p>" for paragraph in _LD_PARAGRAPHS)
        + '<div class="author-bio"><p>Dana Whitfield is the agriculture reporter for the Valley Courier.'
        "</p></div></body></html>"
    ),
    paragraphs=_LD_PARAGRAPHS,
    gold={
        "authors": ["Dana Whitfield"],
        "date": "2025-03-14",
        "title": "Orchard Subsidies Lift Valley Jobs",
        "publication": ["Valley Courier"],
        "quals_keys": [["agriculture reporter"]],
        "confirmed": True,
    },
)

_PF_PARAGRAPHS: Final = (
    "Engineers measured silt depth near the eastern harbor.",
    "Without dredging the channel narrows and cargo vessels must wait offshore.",
)
PF_PAGE: Final = InventedPage(
    case_id="pf-901",
    event="PF",
    source_type="think tank",
    need="Harbor dredging protects shipping lanes",
    url="https://tidewater.example/2024/06/harbor-dredging-costs",
    html=(
        "<html><head><title>Harbor Dredging Costs | Tidewater Institute</title>"
        '<meta name="author" content="Rafael Ortiz">'
        f'<meta name="citation_doi" content="{PF_DOI}">'
        '<meta property="og:title" content="Harbor Dredging Costs">'
        '<meta property="og:site_name" content="Tidewater Institute">'
        '</head><body><p class="byline">By Rafael Ortiz, Senior Fellow</p>'
        '<div class="post-date">June 3, 2024</div>'
        + "".join(f"<p>{paragraph}</p>" for paragraph in _PF_PARAGRAPHS)
        + "</body></html>"
    ),
    paragraphs=_PF_PARAGRAPHS,
    gold={
        "authors": ["Rafael Ortiz"],
        "date": "2024-06",
        "title": "Harbor Dredging Costs",
        "publication": ["Tidewater Institute"],
        "quals_keys": [["senior fellow"], ["tidewater institute", "tidewater"]],
        "confirmed": True,
    },
)

_POLICY_PARAGRAPHS: Final = (
    "Seawall budgets cover a third of the coastline the council surveyed.",
    "Towns without a seawall plan face rising insurance costs.",
)
_POLICY_HTML: Final = (
    "<html><head><title>Seawall Funding Gaps</title>"
    '<script type="application/ld+json">'
    + json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Report",
            "headline": "Seawall Funding Gaps",
            "author": {"@type": "Organization", "name": "Coastal Resilience Council"},
            "datePublished": "2023-11-02",
            "publisher": {"@type": "Organization", "name": "Coastal Resilience Council"},
        }
    )
    + "</script></head><body>"
    + "".join(f"<p>{paragraph}</p>" for paragraph in _POLICY_PARAGRAPHS)
    + "</body></html>"
)
_POLICY_GOLD: Final = {
    "authors": ["Coastal Resilience Council"],
    "organization": True,
    "author_aliases": ["CRC"],
    "date": "2023-11",
    "title": "Seawall Funding Gaps: A Review",
    "publication": ["Coastal Resilience Council"],
    "quals_keys": [],
    "confirmed": True,
}
POLICY_PAGE: Final = InventedPage(
    case_id="policy-901",
    event="Policy",
    source_type="report",
    need="Seawall funding falls short",
    url="https://coastal.example/reports/seawall-funding-gaps",
    html=_POLICY_HTML,
    paragraphs=_POLICY_PARAGRAPHS,
    gold=_POLICY_GOLD,
)
POLICY_DUPLICATE: Final = InventedPage(
    case_id="policy-902",
    event="Policy",
    source_type="report",
    need="Seawall funding falls short",
    url="https://coastal.example/reports/seawall-funding-gaps",
    html=_POLICY_HTML,
    paragraphs=_POLICY_PARAGRAPHS,
    gold=_POLICY_GOLD,
)
"""The same card again under another case ID."""

PAGES: Final = (LD_PAGE, PF_PAGE, POLICY_PAGE, POLICY_DUPLICATE)
SPLIT: Final = {"ld-901": "dev", "pf-901": "dev", "policy-901": "held-out", "policy-902": "held-out"}


@dataclass(frozen=True)
class InventedWorld:
    root: Path
    fixtures: Path
    snapshots: Path
    split_file: Path
    gold_file: Path
    crossref: Path
    reports: Path
    detail: Path

    def cli_arguments(self, *extra: str) -> list[str]:
        return [
            "--fixtures",
            str(self.fixtures),
            "--split-file",
            str(self.split_file),
            "--gold-file",
            str(self.gold_file),
            "--snapshots",
            str(self.snapshots),
            "--crossref-cache",
            str(self.crossref),
            "--reports",
            str(self.reports),
            "--detail",
            str(self.detail),
            "--author-pages",
            str(self.root / "author-pages"),
            *extra,
        ]


def _expected(page: InventedPage) -> dict[str, Any]:
    return {
        "format": snapshots.EXPECTED_FORMAT,
        "case_id": page.case_id,
        "tag": page.need,
        "cite": {"short_cite": "Invented 26", "full_cite": "Invented 26, an invented source for a test"},
        "research_need": page.need,
        "segments": [[0, len(page.paragraphs[0])]],
        "spans": [],
    }


def build_invented_world(
    root: Path, pages: Sequence[InventedPage] = PAGES, split: Mapping[str, str] = SPLIT
) -> InventedWorld:
    """The world under `root`: fixtures, snapshot copies, the split and the gold. The Crossref cache
    folder is named and left empty."""
    world = InventedWorld(
        root=root,
        fixtures=root / "golden_cards",
        snapshots=root / "golden-snapshots",
        split_file=root / "split.json",
        gold_file=root / "cite_gold.json",
        crossref=root / "crossref",
        reports=root / "reports",
        detail=root / "cite-eval",
    )
    gold: dict[str, Any] = {}
    for number, page in enumerate(pages, start=1):
        service = SnapshotService(
            blobs=InMemorySnapshotStore(),
            clock=FixedClock(FETCHED_AT),
            id_generator=SequentialIdGenerator(f"S{number}"),
        )
        snapshot = run(
            service.create(
                article_id=SequentialIdGenerator(f"A{number}").new_id(),
                raw_bytes=page.html.encode(),
                extracted_text=page.text,
                canonical_url=page.url,
                retrieved_url=page.url,
                retrieved_at=FETCHED_AT,
                extractor_version="invented-extractor/1",
                provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
                access_status=AccessStatus.ACCESSIBLE,
                content_type="text/html; charset=utf-8",
            )
        )
        loaded = run(service.load(snapshot))
        snapshots.write_snapshot_copy(loaded, world.snapshots / page.case_id)
        record = snapshots.SnapshotRecord.of(loaded, url=page.url, final_url=page.url)
        folder = world.fixtures / page.case_id
        folder.mkdir(parents=True)
        case = {
            "case_id": page.case_id,
            "event": page.event,
            "season": "2026-27",
            "source_type": page.source_type,
            "research_need": page.need,
            "coach_cut_and_reviewed_for_names": True,
            "snapshot": record.to_json(),
        }
        (folder / "case.json").write_text(json.dumps(case, indent=2), encoding="utf-8")
        (folder / "expected.json").write_text(json.dumps(_expected(page), indent=2), encoding="utf-8")
        gold[page.case_id] = dict(page.gold)
    split_document = {
        "format": "card-span-split/1",
        "cases": {page.case_id: split[page.case_id] for page in pages},
    }
    world.split_file.write_text(json.dumps(split_document, indent=2), encoding="utf-8")
    world.gold_file.write_text(
        json.dumps({"format": "cite-gold/1", "cases": gold}, indent=2), encoding="utf-8"
    )
    return world
