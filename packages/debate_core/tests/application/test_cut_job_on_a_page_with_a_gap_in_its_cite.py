"""A cut job on a page that states a part of its cite in a way nobody can trust, or not at all (`v1-e42-t26`):
a site's account for its author (`v1-e09-t64`), a date the reader refuses, a guess, or nothing.

The pages are invented and their cites are harvested for real: the cut, the citation service and the verifier
are the CLI's own, over the card world's in-memory stores. The model's answers are offsets. The tub's pages
are `packages/debate_api/tests/test_cut_page_with_a_gap_in_its_cite.py`'s.
"""

from __future__ import annotations

import io
import json
import logging
import zipfile
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import timedelta
from typing import Any, Final, cast

import docx
import pytest
from tests.fixtures.card.card_world import REPOSITORY_ROOT, CardWorld, paragraphs_of
from tests.fixtures.card.every_page_router import EveryPageRouter

from debate_core.application.article_fetch import FetchReport, SnapshotSummary
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.record import CutState
from debate_core.application.cut_jobs.runner import CutJobRunner, CutPipeline
from debate_core.application.cut_jobs.service import CutJobService
from debate_core.application.export_service import ExportService
from debate_core.application.federated_search import SearchTopics
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.domain import AccessStatus, CitationFieldSource, VerificationStatus
from debate_core.evidence.docx_manifest_part import embedded_manifest_bytes
from debate_core.evidence.docx_renderer import render_cards_docx
from debate_core.evidence.format_profile import load_format_profiles
from debate_core.evidence.manifest import CardManifest
from debate_core.testing.contracts.cut_job_store import CREATED_AT, JOB_ID, ROOMY_CAPS, a_cut_job, reserve
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore

pytestmark = pytest.mark.anyio

PROFILE: Final = load_format_profiles(REPOSITORY_ROOT / "config" / "format_profiles")["team-default"]
CASE: Final = "news-article"
"""The page's text and address. The address holds a date, which the reader takes for a guess."""


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def page_stating(title: str = "Silt Rises in the Harbor", **changes: object) -> bytes:
    """A page that states every field of its cite, but for `changes`: None states nothing."""
    stated = {
        "@type": "NewsArticle",
        "headline": "Silt Rises in the Harbor",
        "author": {"@type": "Person", "name": "Mara Quell"},
        "datePublished": "2026-09-14",
        "publisher": {"@type": "Organization", "name": "Harbor Tides"},
        **changes,
    }
    kept = {name: value for name, value in stated.items() if value is not None}
    text = "".join(f"<p>{paragraph}</p>" for paragraph in paragraphs_of(CASE))
    return (
        f'<html><head><title>{title}</title><script type="application/ld+json">{json.dumps(kept)}</script>'
        f"</head><body><main>{text}</main></body></html>"
    ).encode()


class LinkedPage:
    """The one page a job's link opens, and the pipeline that cuts it."""

    def __init__(self, raw: bytes) -> None:
        self._raw = raw
        self._world: CardWorld | None = None
        self.records: list[AuditRecord] = []

    @asynccontextmanager
    async def open(
        self, *, watch: Callable[[ModelRouter], ModelRouter], **_: object
    ) -> AsyncGenerator[CutPipeline]:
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
            short_text_characters=2500,
        )

    def record(self, record: AuditRecord) -> None:
        self.records.append(record)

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


THE_GUESSED_DAY: Final = ("September 14", "2026-09-14")


@pytest.mark.parametrize(
    ("page", "gaps", "begins", "values"),
    [
        (page_stating(), (), "Quell 26 [Mara Quell; ", ()),
        (
            page_stating(author={"@type": "Person", "name": "admin"}),
            ("authors",),
            "[ADD AUTHOR] 26 [[ADD AUTHOR]; ",
            ("admin",),
        ),
        (page_stating(author=None), ("authors",), "[ADD AUTHOR] 26 [[ADD AUTHOR]; ", ()),
        (
            page_stating(datePublished="14/09/2026"),
            ("published_at",),
            "Quell [ADD YEAR] [Mara Quell; ",
            ("14/09/2026", *THE_GUESSED_DAY),
        ),
        (
            page_stating(datePublished=None),
            ("published_at",),
            "Quell [ADD YEAR] [Mara Quell; ",
            THE_GUESSED_DAY,
        ),
        (
            page_stating(title="Tides Nobody Vouches For", headline=None),
            ("title",),
            'Quell 26 [Mara Quell; "[ADD TITLE]"; ',
            ("Tides Nobody", "Vouches"),
        ),
        (page_stating(publisher=None), ("publication",), "Quell 26 [Mara Quell; ", ()),
    ],
    ids=[
        "whole",
        "a-sites-account",
        "no-author",
        "a-date-the-reader-refuses",
        "a-guess-at-the-date",
        "a-guess-at-the-title",
        "no-publication",
    ],
)
async def test_a_cut_job_keeps_no_value_nobody_could_confirm_in_anything_it_writes(
    page: bytes, gaps: tuple[str, ...], begins: str, values: tuple[str, ...], caplog: pytest.LogCaptureFixture
) -> None:
    """The manifest, every part of the Word file, the job's record, the audit log and the worker's log."""
    caplog.set_level(logging.DEBUG)
    linked, jobs, results = LinkedPage(page), InMemoryCutJobStore(), InMemoryCutResultStore()
    reserve(jobs, a_cut_job(link="https://harbor.example/work/silt"))

    await CutJobRunner(
        jobs=jobs,
        results=results,
        audit=linked,
        clock=lambda: CREATED_AT + timedelta(seconds=3),
        open_pipeline=linked.open,
    ).run(JOB_ID)

    job = jobs.jobs[JOB_ID]
    assert (job.state, job.failure, job.cite_gaps) == (CutState.DONE, None, gaps)
    manifest, document = results.manifests[JOB_ID].decode(), results.documents[JOB_ID]
    with zipfile.ZipFile(io.BytesIO(document)) as parts:
        file = "\n".join(parts.read(name).decode() for name in parts.namelist())
    kept = CardManifest.model_validate_json(manifest)
    card = FinishedCard.of(kept.cards[0], kept.snapshots[0], cite_gaps=job.cite_gaps)
    assert card.cite.startswith(begins)
    written = {
        "manifest": manifest,
        "Word file": file,
        "record": str(asdict(job)),
        "audit": "".join(record.to_json() for record in linked.records),
        "log": caplog.text,
        "page": str(asdict(card)),
    }
    assert all(written.values())
    assert [(where, value) for where, text in written.items() for value in values if value in text] == []


async def test_the_workers_own_file_of_a_cut_with_gaps_is_given_with_its_cite_finished() -> None:
    """`v1-e42-t27`. The tub changes the cite's words in the file the worker wrote, and not one other byte."""
    linked, jobs, results = (
        LinkedPage(page_stating(author=None, datePublished=None)),
        InMemoryCutJobStore(),
        InMemoryCutResultStore(),
    )
    asked = reserve(jobs, a_cut_job(link="https://harbor.example/work/silt"))
    now = CREATED_AT + timedelta(minutes=5)
    await CutJobRunner(
        jobs=jobs, results=results, audit=linked, clock=lambda: now, open_pipeline=linked.open
    ).run(JOB_ID)
    nobody = cast(Any, None)
    tub = CutJobService(
        jobs=jobs,
        results=results,
        worker=nobody,
        audit=linked,
        clock=lambda: now,
        caps=ROOMY_CAPS,
        choices=nobody,
    )

    typed = {"authors": "Una <Marsh>", "year": "2025", "month": "11"}
    assert tub.fill_in_cite(JOB_ID, typed, subject=asked.owner, role=Role.STUDENT)
    card = tub.copy(JOB_ID, subject=asked.owner, role=Role.STUDENT)
    document = tub.document(JOB_ID, subject=asked.owner, role=Role.STUDENT)

    assert card is not None and document is not None
    assert card.cite.startswith("<Marsh> 25 [Una <Marsh>; ") and "; November 2025; " in card.cite
    assert card.cite.endswith("; author and date added by hand, not confirmed]")
    worker, given = (
        {name: package.read(name) for name in package.namelist()}
        for package in (zipfile.ZipFile(io.BytesIO(file)) for file in (results.documents[JOB_ID], document))
    )
    assert [name for name in worker if worker[name] != given[name]] == ["word/document.xml"]
    before, after = (parts["word/document.xml"].split(b"</w:p>") for parts in (worker, given))
    assert [place for place, was in enumerate(before) if was != after[place]] == [1]
    assert docx.Document(io.BytesIO(document)).paragraphs[1].text == card.cite
    (kept,) = CardManifest.model_validate_json(embedded_manifest_bytes(document)).cards
    assert kept.verification_status is VerificationStatus.UNVERIFIED
    assert (kept.citation.authors.source, kept.citation.published_at.source) == (
        CitationFieldSource.MISSING,
        CitationFieldSource.MISSING,
    )
