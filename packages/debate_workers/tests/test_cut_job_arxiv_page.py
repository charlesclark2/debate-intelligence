"""A cut of an arXiv paper reads the paper's abstract page, and ends as it did before when it can't
(`v1-e42-t33`). That its cite is the command line's is in `test_cut_job_parity.py`, and that the request goes
through the address check is in `test_cut_job_requests.py`.
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
from collections.abc import Sequence
from io import StringIO
from pathlib import Path
from typing import Any

import httpx
import pytest
from tests.fixtures.http.cassettes import Cassette, ReplayTransport

from debate_core.application.cut_jobs import limits
from debate_core.application.cut_jobs.record import CutState
from debate_core.application.ports.cite_pages import CitePage
from debate_core.integrations.cite_pages import FileCitePages
from debate_workers.worker_logging import configure_worker_logging

from .arxiv_paper import (
    ABSTRACT,
    AR5IV_LINK,
    AR5IV_ROBOTS,
    PDF_LINK,
    ROBOTS,
    abstract_page,
    arxiv_pages,
    arxiv_transport,
)
from .cut_worker_world import JOB_ID, TABLE, CutWorkerWorld

FIVE_MEGABYTES = 5 * 1024 * 1024


@pytest.mark.parametrize(
    ("answers", "link", "asked"),
    [
        (arxiv_pages(status=404), PDF_LINK, [ROBOTS, PDF_LINK, ABSTRACT]),
        (arxiv_pages(status=503), PDF_LINK, [ROBOTS, PDF_LINK, ABSTRACT]),
        (arxiv_pages(page=abstract_page("2403.11111")), PDF_LINK, [ROBOTS, PDF_LINK, ABSTRACT]),
        (
            arxiv_pages(page=abstract_page() + b" " * FIVE_MEGABYTES),
            PDF_LINK,
            [ROBOTS, PDF_LINK, ABSTRACT],
        ),
        (arxiv_pages(robots=b"User-agent: *\nDisallow: /abs/\n"), PDF_LINK, [ROBOTS, PDF_LINK]),
        (arxiv_pages(), AR5IV_LINK, [AR5IV_ROBOTS, AR5IV_LINK]),
    ],
    ids=["missing", "busy", "another-paper", "too-large", "refused-by-robots", "an-address-inside-a-network"],
)
def test_a_cut_job_whose_abstract_page_cannot_be_read_gives_the_card_it_gave_before(
    cut_world: CutWorkerWorld, answers: Any, link: str, asked: list[str]
) -> None:
    """The page is asked for once at most, and what is left is the PDF's own cite with its gaps marked."""

    looked_up: list[str] = []

    async def look_up(host: str, port: int) -> Sequence[Any]:
        looked_up.append(host)
        inside = host == "arxiv.org" and link == AR5IV_LINK
        return [ipaddress.ip_address("10.0.0.7" if inside else "93.184.216.34")]

    cut_world.pages = arxiv_transport(*answers)
    cut_world.queue(link=link)

    job = cut_world.run(cut_world.worker(resolver=look_up))

    assert (job.state, job.failure) == (CutState.DONE, None)
    assert job.cite_gaps == ("authors", "title", "publication", "published_at")
    manifest = cut_world.results.read_manifest(JOB_ID)
    assert manifest is not None
    assert "abs/" not in manifest.decode()
    assert "could not be read" not in manifest.decode()
    assert cut_world.pages.requested == asked
    assert "arxiv.org" in looked_up, "the page's own host went through the address check"


def test_a_cut_job_whose_abstract_page_is_slow_ends_without_it(
    cut_world: CutWorkerWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    class NeverAnswersForThePage(ReplayTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            answer = await super().handle_async_request(request)
            if str(request.url) == ABSTRACT:
                await asyncio.sleep(20)
            return answer

    monkeypatch.setattr(limits, "LINKED_PAGES_SECONDS", 0.05)
    cut_world.pages = NeverAnswersForThePage(
        [Cassette("arxiv", "preprint", PDF_LINK, "invented", arxiv_pages())]
    )
    cut_world.queue(link=PDF_LINK)

    job = cut_world.run()

    assert (job.state, job.cite_gaps) == (
        CutState.DONE,
        ("authors", "title", "publication", "published_at"),
    )
    assert cut_world.pages.requested == [ROBOTS, PDF_LINK, ABSTRACT]


def test_an_abstract_page_is_kept_in_the_jobs_folder_alone_and_named_in_no_log(
    cut_world: CutWorkerWorld,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    own_root_logger: logging.Logger,
) -> None:
    stream = StringIO()
    configure_worker_logging(stream)
    own_root_logger.setLevel(logging.DEBUG)
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    kept: list[Path] = []
    keep = FileCitePages.keep

    def and_looks(self: FileCitePages, page: CitePage) -> None:
        keep(self, page)
        kept.extend(tmp_path.glob("cut-job-*/cite-pages/*.json"))

    monkeypatch.setattr(FileCitePages, "keep", and_looks)
    cut_world.pages = arxiv_transport()
    cut_world.queue(link=PDF_LINK)

    assert cut_world.run().state is CutState.DONE

    assert len(kept) == 1
    assert list(tmp_path.iterdir()) == []
    written = stream.getvalue() + json.dumps(cut_world.audit_records())
    assert JOB_ID in written
    items = json.dumps(cut_world.dynamodb.scan(TableName=TABLE)["Items"])
    for word in ("abs/", "Quell", "Asher", "Counting Tides"):
        assert word not in written
        assert word not in items
    assert "arxiv" not in written.lower()
