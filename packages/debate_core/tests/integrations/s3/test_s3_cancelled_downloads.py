"""A cancelled download waits for its thread, so the thread writes nothing afterwards (`v1-e32-t74`).

Each test holds a download's thread back with an event it sets itself, and deletes the download's folder as
a command does when it is stopped.
"""

from __future__ import annotations

import asyncio
import gc
import tempfile
import threading
from collections.abc import Awaitable, Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import pytest

from debate_core.application.ports.evidence_versions import ObjectVersion
from debate_core.integrations.s3 import S3EvidenceObjectStore, S3EvidenceVersionStore
from debate_core.integrations.s3.earlier_reports import S3EarlierReports

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

pytestmark = pytest.mark.anyio

KEY: Final = "manifests/synthld26/2026-09-15.jsonl"
BODY: Final = b'{"bytes":48213}\n'


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class HeldDownload:
    """One store's download to a file, whose thread stands still from `started` until `let_go`."""

    def __init__(self, store: Any, blocking: str, download: Callable[[Path], Awaitable[Any]]) -> None:
        self.store, self.download = store, download
        self.started, self.let_go, self.ended = threading.Event(), threading.Event(), threading.Event()
        self.failure: Exception | None = None
        really = getattr(store, blocking)

        def held(*arguments: Any) -> Any:
            self.started.set()
            try:
                assert self.let_go.wait(10)
                if self.failure is not None:
                    raise self.failure
                return really(*arguments)
            finally:
                self.ended.set()

        setattr(store, blocking, held)

    async def into_a_folder_of_its_own(self, beside: Path) -> None:
        """What a command does: download into a scratch folder, which goes however the download ends."""
        with tempfile.TemporaryDirectory(dir=beside) as scratch:
            await self.download(Path(scratch) / "manifests" / "file.jsonl")


@pytest.fixture
def an_object(evidence_bucket: str, s3_client: S3Client) -> Iterator[HeldDownload]:
    s3_client.put_object(Bucket=evidence_bucket, Key=KEY, Body=BODY)
    store = S3EvidenceObjectStore(bucket=evidence_bucket, client=s3_client)
    held = HeldDownload(store, "_get_file", lambda path: store.get_file(KEY, path))
    yield held
    held.let_go.set()


@pytest.fixture
def an_older_version(evidence_bucket: str, s3_client: S3Client) -> Iterator[HeldDownload]:
    s3_client.put_object(Bucket=evidence_bucket, Key=KEY, Body=BODY)
    store = S3EvidenceVersionStore(bucket=evidence_bucket, client=s3_client)
    version = ObjectVersion(key=KEY, version_id=None)
    held = HeldDownload(store, "_get_version_file", lambda path: store.get_version_file(version, path))
    yield held
    held.let_go.set()


@pytest.fixture
def an_earlier_report(evidence_bucket: str, s3_client: S3Client) -> Iterator[HeldDownload]:
    s3_client.put_object(Bucket=evidence_bucket, Key=KEY, Body=BODY)
    with ThreadPoolExecutor(1) as threads:
        store = S3EarlierReports(bucket=evidence_bucket, client=s3_client, threads=threads)
        held = HeldDownload(store, "_get_file", lambda path: store.get_file(KEY, path))
        yield held
        held.let_go.set()


@pytest.mark.parametrize("kind", ["an_object", "an_older_version", "an_earlier_report"])
@pytest.mark.parametrize(
    ("cancels", "fails"), [(1, False), (3, True)], ids=["one cancel", "three cancels, and it fails"]
)
async def test_a_cancelled_download_leaves_no_file_once_its_folder_is_deleted(
    request: pytest.FixtureRequest, tmp_path: Path, kind: str, cancels: int, fails: bool
) -> None:
    held: HeldDownload = request.getfixturevalue(kind)
    held.failure = ConnectionError("the download itself failed") if fails else None
    command = asyncio.ensure_future(held.into_a_folder_of_its_own(tmp_path))
    assert await asyncio.to_thread(held.started.wait, 10)

    for _ in range(cancels):
        command.cancel()
        await asyncio.wait({command}, timeout=0.02)
    returned_first = command.done()
    held.let_go.set()
    assert await asyncio.to_thread(held.ended.wait, 10)
    with pytest.raises(asyncio.CancelledError):
        await command

    assert list(tmp_path.iterdir()) == []
    assert not returned_first


async def test_a_download_cancelled_before_its_thread_runs_never_runs_and_is_not_waited_for(
    evidence_bucket: str, s3_client: S3Client, tmp_path: Path
) -> None:
    """Every thread is busy with another download, which could take minutes."""
    store = S3EvidenceObjectStore(bucket=evidence_bucket, client=s3_client)
    asked: list[object] = []
    busy = threading.Event()
    store._get_file = lambda *arguments: asked.append(arguments)  # type: ignore[method-assign, assignment]  # pyright: ignore
    with ThreadPoolExecutor(1) as shared:
        asyncio.get_running_loop().set_default_executor(shared)
        shared.submit(busy.wait, 10)
        queued = asyncio.ensure_future(store.get_file(KEY, tmp_path / "file.jsonl"))
        await asyncio.sleep(0)
        queued.cancel()
        done, _ = await asyncio.wait({queued}, timeout=5)
        busy.set()
        assert done == {queued}
        assert queued.cancelled()
    assert asked == []


class Stopped(Exception):
    """What SIGTERM raises in the main thread, wherever it stands."""


async def test_a_stop_raised_while_the_thread_starts_waits_for_that_thread(
    an_object: HeldDownload, tmp_path: Path
) -> None:
    """The caller is never given the download's future then, and the thread runs all the same."""

    class InterruptedAsItStarts(ThreadPoolExecutor):
        def submit(self, fn: Any, /, *args: Any, **kwargs: Any) -> Future[Any]:
            super().submit(fn, *args, **kwargs)
            assert an_object.started.wait(10)
            raise Stopped

    with InterruptedAsItStarts(1) as threads:
        asyncio.get_running_loop().set_default_executor(threads)
        command = asyncio.ensure_future(an_object.into_a_folder_of_its_own(tmp_path))
        await asyncio.wait({command}, timeout=0.02)
        an_object.let_go.set()
        with pytest.raises(Stopped):
            await command

    assert list(tmp_path.iterdir()) == []


def test_a_command_whose_loop_is_closed_under_it_deletes_its_folder_after_the_thread_has_ended(
    an_object: HeldDownload, tmp_path: Path
) -> None:
    """A second SIGTERM cuts asyncio's own closing short, and nothing awaits the download any more."""
    loop, threads = asyncio.new_event_loop(), ThreadPoolExecutor(1)
    loop.set_default_executor(threads)
    command = loop.create_task(an_object.into_a_folder_of_its_own(tmp_path))
    while not an_object.started.is_set():
        loop.run_until_complete(asyncio.sleep(0))
    command.cancel()
    loop.run_until_complete(asyncio.sleep(0))
    loop.close()
    del command, loop
    gc.collect()
    an_object.let_go.set()
    threads.shutdown(wait=True)
    gc.collect()

    assert list(tmp_path.iterdir()) == []


async def test_a_wait_that_has_ended_no_longer_asks_for_the_line(
    an_object: HeldDownload, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stopped `caselist pull` goes on to save its state, and would say then that it is waiting."""
    loop = asyncio.get_running_loop()
    timers: list[asyncio.TimerHandle] = []
    really = loop.call_later

    def call_later(delay: float, callback: Any, *arguments: Any, **more: Any) -> asyncio.TimerHandle:
        timer = really(delay, callback, *arguments, **more)
        if callback is say:
            timers.append(timer)
        return timer

    def say() -> None:
        raise AssertionError("the wait was short")

    monkeypatch.setattr(loop, "call_later", call_later)
    an_object.store._on_long_wait = say
    command = asyncio.ensure_future(an_object.into_a_folder_of_its_own(tmp_path))
    assert await asyncio.to_thread(an_object.started.wait, 10)
    command.cancel()
    await asyncio.wait({command}, timeout=0.02)
    an_object.let_go.set()
    with pytest.raises(asyncio.CancelledError):
        await command

    assert [timer.cancelled() for timer in timers] == [True]
