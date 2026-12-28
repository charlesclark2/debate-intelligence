"""A cut job on a page whose only author is the site's account (v1-e09-t64).

The page is invented and its cite is harvested for real: the cut, the citation service and the verifier are
the CLI's own, over the card world's in-memory stores. The model's answers are offsets.
"""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any, Final, cast

import pytest
from tests.fixtures.card.card_world import REPOSITORY_ROOT, CardWorld, paragraphs_of
from tests.fixtures.card.every_page_router import EveryPageRouter

from debate_core.application.article_fetch import FetchReport, SnapshotSummary
from debate_core.application.cut_jobs.record import CutFailure, CutState, failure_message
from debate_core.application.cut_jobs.runner import CutJobRunner, CutPipeline
from debate_core.application.export_service import ExportService
from debate_core.application.federated_search import SearchTopics
from debate_core.application.ports.model_router import ModelRouter
from debate_core.domain import AccessStatus
from debate_core.evidence.docx_renderer import render_cards_docx
from debate_core.evidence.format_profile import load_format_profiles
from debate_core.testing.contracts.cut_job_store import CREATED_AT, JOB_ID, a_cut_job, reserve
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore

pytestmark = pytest.mark.anyio

PROFILE: Final = load_format_profiles(REPOSITORY_ROOT / "config" / "format_profiles")["team-default"]
CASE: Final = "news-article"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def posted_by(author: str) -> bytes:
    """A page that states every field of its cite, its author being `author`."""
    stated = {
        "@type": "NewsArticle",
        "headline": "Silt Rises in the Harbor",
        "author": {"@type": "Person", "name": author},
        "datePublished": "2026-09-14",
        "publisher": {"@type": "Organization", "name": "Harbor Tides"},
    }
    text = "".join(f"<p>{paragraph}</p>" for paragraph in paragraphs_of(CASE))
    return (
        f'<html><head><script type="application/ld+json">{json.dumps(stated)}</script></head>'
        f"<body><main><h1>Silt Rises in the Harbor</h1>{text}</main></body></html>"
    ).encode()


class LinkedPage:
    """The one page a job's link opens, and the pipeline that cuts it."""

    def __init__(self, raw: bytes) -> None:
        self._raw = raw
        self._world: CardWorld | None = None

    @asynccontextmanager
    async def open(self, *, watch: Callable[[ModelRouter], ModelRouter]) -> AsyncGenerator[CutPipeline]:
        self._world = world = CardWorld(watch(EveryPageRouter()))
        nobody = cast(Any, None)
        yield CutPipeline(
            topics=SearchTopics(known=(a_cut_job().topic_id,)),
            reading=nobody,
            searching=nobody,
            fetching=self,
            cutting=world.card_service,
            export=ExportService(articles=world.articles, clock=world.clock, render_docx=render_cards_docx),
            profile=PROFILE,
            spend=self,
        )

    def record(self, record: object) -> None:
        pass

    def usd(self) -> float:
        return 0.25

    async def retrieve(self, url: str) -> FetchReport:
        assert self._world is not None
        snapshot = (await self._world.add_page(CASE, raw_bytes=self._raw)).snapshot
        return FetchReport.model_construct(
            access_status=AccessStatus.ACCESSIBLE,
            reason="read",
            evidence=None,
            fetched=True,
            snapshot=SnapshotSummary.model_construct(snapshot_id=snapshot.snapshot_id),
        )


@pytest.mark.parametrize(
    ("author", "state", "failure"),
    [
        ("Mara Quell", CutState.DONE, None),
        ("admin", CutState.FAILED, CutFailure.CITE_NOT_CONFIRMED),
    ],
)
async def test_a_page_that_names_only_an_account_ends_with_no_card_and_the_cites_own_words(
    author: str, state: CutState, failure: CutFailure | None
) -> None:
    linked, jobs, results = LinkedPage(posted_by(author)), InMemoryCutJobStore(), InMemoryCutResultStore()
    reserve(jobs, a_cut_job(link="https://harbor.example/work/silt"))

    await CutJobRunner(
        jobs=jobs,
        results=results,
        audit=linked,
        clock=lambda: CREATED_AT + timedelta(seconds=3),
        open_pipeline=linked.open,
    ).run(JOB_ID)

    job = jobs.jobs[JOB_ID]
    assert (job.state, job.failure) == (state, failure)
    assert (JOB_ID in results.manifests) is (failure is None)
    if job.failure is not None:
        assert failure_message(job.failure) == (
            "A passage was found, and it matches its article. But part of the cite, such as who wrote the "
            "article or when it was published, could not be confirmed, so no card is shown. Try another "
            "article. If you gave a link, you can also show it to your coach."
        )
