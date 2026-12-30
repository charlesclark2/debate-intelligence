"""How the landscape pages read an earlier topic's report from the bucket (`v1-e39-t39`)."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from debate_core.application.errors import NotFound
from debate_core.integrations.s3 import S3EvidenceObjectStore
from debate_core.integrations.s3.earlier_reports import S3EarlierReports

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

pytestmark = pytest.mark.anyio

KEY = "reports/landscape/synthld26/2026-12-01/report.md"
REPORT = b"# Argument landscape: synthld26 through 2026-12-01\n"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def own_threads() -> Iterator[ThreadPoolExecutor]:
    with ThreadPoolExecutor(1) as threads:
        yield threads


@pytest.fixture
def reports(evidence_bucket: str, s3_client: S3Client, own_threads: ThreadPoolExecutor) -> S3EarlierReports:
    return S3EarlierReports(bucket=evidence_bucket, client=s3_client, threads=own_threads)


async def test_only_the_bytes_asked_for_are_read_and_a_shorter_file_is_read_whole(
    reports: S3EarlierReports, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(Bucket=evidence_bucket, Key=KEY, Body=REPORT)

    assert await reports.first_bytes(KEY, 8) == REPORT[:8]
    assert await reports.first_bytes(KEY, 8192) == REPORT


async def test_the_first_bytes_of_a_file_that_is_not_there_are_not_found(reports: S3EarlierReports) -> None:
    with pytest.raises(NotFound):
        await reports.first_bytes(KEY, 8)


@pytest.mark.parametrize("read", ["first bytes", "whole"])
async def test_a_read_that_hangs_leaves_the_shared_threads_to_the_newest_reports(
    reports: S3EarlierReports,
    s3_client: S3Client,
    evidence_bucket: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    read: str,
) -> None:
    """Change A: here the shared pool has one thread, and on the function six."""
    s3_client.put_object(Bucket=evidence_bucket, Key=KEY, Body=REPORT)
    let_go = threading.Event()
    call = "get_object" if read == "first bytes" else "download_file"
    really: Any = getattr(s3_client, call)

    def hung(**asked: Any) -> Any:
        assert let_go.wait(10)
        return really(**asked)

    monkeypatch.setattr(s3_client, call, hung)
    newest = S3EvidenceObjectStore(bucket=evidence_bucket, client=s3_client)
    with ThreadPoolExecutor(1) as shared:
        asyncio.get_running_loop().set_default_executor(shared)
        reading = asyncio.ensure_future(
            reports.first_bytes(KEY, 8) if read == "first bytes" else reports.get_file(KEY, tmp_path / "it")
        )
        await asyncio.sleep(0.01)
        try:
            listed = await asyncio.wait_for(newest.list_objects("reports/landscape/"), 5)
            assert not reading.done()
        finally:
            let_go.set()
        await reading
    assert [one.key for one in listed] == [KEY]
