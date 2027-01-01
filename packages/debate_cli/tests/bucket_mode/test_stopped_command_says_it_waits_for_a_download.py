"""The one line a stopped command prints while a download it started has not ended (`v1-e32-t74`)."""

from __future__ import annotations

import asyncio
import io
import signal
import threading
from pathlib import Path
from typing import Any

import pytest
from tests.fixtures.parse_pipeline.build_parse_world import CASELIST, WEEKS

from debate_cli.container import ServiceContainer
from debate_cli.download_wait_notice import STILL_WAITING, DownloadWaitNotice
from debate_cli.exit_codes import ExitCode
from debate_cli.output import CliOutput
from debate_core.application.caselist import run_state
from debate_core.application.settings import load_settings
from debate_core.integrations import cancelled_downloads
from debate_core.integrations.s3 import S3EvidenceObjectStore, S3EvidenceVersionStore

World = Any
"""`conftest.py`'s world, which a test module cannot import by name."""

AT_ONCE = 3


@pytest.mark.parametrize("long", [True, False], ids=["a long wait", "a short wait"])
def test_a_stopped_command_says_once_that_it_waits_and_only_when_the_wait_is_long(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, long: bool
) -> None:
    """Three downloads of one restore are under way when control-C comes, and each asks for the line."""
    world.listing(WEEKS[0].snapshot)
    assert world.pull()["exit_code"] == ExitCode.OK
    world.seed()
    get_file, download = S3EvidenceObjectStore.get_file, S3EvidenceObjectStore._get_file  # pyright: ignore[reportPrivateUsage]
    wait_for, say = cancelled_downloads._ended, DownloadWaitNotice.__call__  # pyright: ignore[reportPrivateUsage]
    loops: list[asyncio.AbstractEventLoop] = []

    def interrupt() -> None:
        # From the loop, not from this thread: a signal that lands just as the loop goes to sleep isn't
        # handled until something wakes it, and here nothing would before the downloads give up.
        loops[-1].call_soon_threadsafe(signal.raise_signal, signal.SIGINT)

    under_way = threading.Barrier(AT_ONCE, action=interrupt)
    let_go = threading.Event()
    waited_for: list[object] = []
    asked: list[object] = []

    async def on_this_loop(store: S3EvidenceObjectStore, key: str, destination: Path) -> Any:
        loops.append(asyncio.get_running_loop())
        return await get_file(store, key, destination)

    def held(store: S3EvidenceObjectStore, key: str, destination: Path) -> Any:
        if key.startswith("parsed/"):
            under_way.wait(10)
            assert let_go.wait(10)
        return download(store, key, destination)

    async def waiting(thread: Any, on_long_wait: Any) -> None:
        if not thread.done():
            waited_for.append(thread)
        if not long and len(waited_for) == AT_ONCE:
            let_go.set()
        await wait_for(thread, on_long_wait)

    def saying(notice: DownloadWaitNotice) -> None:
        say(notice)
        asked.append(notice)
        if len(asked) == AT_ONCE:
            let_go.set()

    monkeypatch.setattr(run_state, "_PARALLEL_DOWNLOADS", AT_ONCE)
    monkeypatch.setattr(S3EvidenceObjectStore, "get_file", on_this_loop)
    monkeypatch.setattr(S3EvidenceObjectStore, "_get_file", held)
    monkeypatch.setattr(cancelled_downloads, "_ended", waiting)
    monkeypatch.setattr(DownloadWaitNotice, "__call__", saying)
    if long:
        monkeypatch.setattr(cancelled_downloads, "LONG_WAIT_SECONDS", 0.01)

    ran = world.invoke(
        "--json", "caselist", "restore-run-state", "--into", str(tmp_path / "copy"), "--caselist", CASELIST
    )

    assert len(waited_for) == AT_ONCE
    assert len(asked) == (AT_ONCE if long else 0)
    assert ran.stderr.splitlines() == ([STILL_WAITING] if long else [])
    assert (ran.exit_code, ran.stdout) == (128 + signal.SIGINT, ""), "as a control-C ended it before"


def test_a_closed_terminal_window_does_not_end_the_wait() -> None:
    """Its stderr is gone, and the window closing is what stopped the command."""

    class Gone(io.StringIO):
        def write(self, text: str, /) -> int:
            raise OSError(5, "Input/output error")

    DownloadWaitNotice(CliOutput(stderr=Gone()))()


def test_every_s3_store_the_commands_use_can_say_that_it_waits(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    given: list[tuple[str, object]] = []
    for store in (S3EvidenceObjectStore, S3EvidenceVersionStore):
        really = store.__init__

        def recorded(self: object, *, really: Any = really, **arguments: Any) -> None:
            given.append((type(self).__name__, arguments.get("on_long_wait")))
            really(self, **arguments)

        monkeypatch.setattr(store, "__init__", recorded)
    monkeypatch.setenv("DEBATE_REMOVAL_PROFILE", "debate-dev-evidence-removal")

    def say() -> None: ...

    container = ServiceContainer(settings_loader=load_settings, on_long_download_wait=say)
    container.evidence_sync(blob_prefix="raw/caselist/synthld26")
    container.caselist_status()
    container.caselist_removal()
    container.takedown_access()

    assert {name for name, _ in given} == {"S3EvidenceObjectStore", "S3EvidenceVersionStore"}
    assert all(listener is say for _, listener in given), given
