"""Every command that writes to an evidence bucket holds the bucket's run lock while it writes (`v1-e40-t04`).

ADR-0020 (4), "Who takes it", and the PM's rulings on the plan (2026-10-24): `caselist publish`,
`caselist parse --publish` and `--publish-only`, `caselist remove --execute`, `caselist
unsuppress --execute`, `caselist retire --bucket --execute` (and `--restore`), `landscape report
--publish`, `tub index publish`, `tub index prune --execute` (`v1-e39-t15`) and `store sync --push
--apply`. `caselist pull` and `caselist seed-run-state` take it inside their own services, because
what they do around it is theirs. A dry run takes nothing.

What the lock is, and what local mode does instead, is
:class:`~debate_core.application.caselist.run_lock.BucketWriteGuard`'s. What is here is the part
that belongs to a process: SIGTERM. While a command holds the lock, SIGTERM (the container's
deadline, `ecs stop-task`) raises
:class:`~debate_core.application.caselist.run_lock.RunTerminated` in the main thread instead of
killing the process outright, so the guard's `finally` releases the lock before the process exits.

`landscape copy` deletes a private copy once its event loop has ended, so it is stopped another way,
through that loop: :func:`stopped_through_the_loop` (`v1-e32-t73`).
"""

from __future__ import annotations

import asyncio
import signal
from collections.abc import Callable, Coroutine, Iterator
from contextlib import contextmanager
from types import FrameType
from typing import Any, Final

from debate_cli.context import CliContext
from debate_core.application.caselist.run_lock import RunTerminated

__all__ = [
    "StoppableLoop",
    "cancelled_on_sigterm",
    "holding_the_bucket_lock",
    "run_holding_the_bucket_lock",
    "stopped_through_the_loop",
    "terminated_on_sigterm",
]

_STOPS: Final = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
"""Control-C, a request to stop, and what a closed terminal window sends."""


@contextmanager
def holding_the_bucket_lock(cli: CliContext, command: str) -> Iterator[None]:
    """Hold what `command` needs to write to this environment's bucket, and stop cleanly on SIGTERM."""
    with terminated_on_sigterm(), cli.services.bucket_write_guard().held(command):
        yield


def run_holding_the_bucket_lock[T](
    cli: CliContext, command: str, work: Callable[[], Coroutine[Any, Any, T]]
) -> T:
    """Run the coroutine `work` builds while holding the lock (:func:`holding_the_bucket_lock`)."""
    with holding_the_bucket_lock(cli, command):
        return asyncio.run(work())


@contextmanager
def terminated_on_sigterm() -> Iterator[None]:
    """For the block, SIGTERM raises :class:`RunTerminated` in the main thread. Restored after.

    Only the main thread may set a handler; anywhere else the block runs as it would without one.

    It raises wherever the main thread stands, which can be inside the start of a worker thread. The
    executor then never records that thread, and `asyncio.run` does not wait for it. A download from the
    bucket does (`v1-e32-t74`), so one into a folder deleted inside the loop leaves nothing. A command that
    deletes private files after its loop uses :func:`stopped_through_the_loop` instead.
    """

    def terminate(signum: int, frame: FrameType | None) -> None:
        del signum, frame
        raise RunTerminated

    try:
        previous = signal.signal(signal.SIGTERM, terminate)
    except ValueError:  # not the main thread
        yield
        return
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


class StoppableLoop:
    """One command's event loop, and whether a signal has told the command to stop.

    A signal is only noted, and the first one cancels the work on the loop. Nothing is raised where the
    main thread happens to stand, so no thread's start and no deletion is cut short. The stop is raised by
    :meth:`run` once every worker thread has ended, and by :meth:`raise_if_stopped`: `KeyboardInterrupt`
    for control-C, :class:`RunTerminated` for the others. A later signal changes nothing.
    """

    def __init__(self) -> None:
        self._told: int | None = None
        self._cancel: Callable[[], object] | None = None

    def note(self, signum: int, frame: FrameType | None) -> None:
        """The signal handler."""
        del frame
        if self._told is None:
            self._told = signum
            if self._cancel is not None:
                self._cancel()

    def run[T](self, work: Coroutine[Any, Any, T]) -> T:
        """Run `work` as `asyncio.run` does, and wait for its worker threads however long they take.

        `asyncio.run` alone gives them five minutes, and one download retried on a dead network can need
        more.
        """
        try:
            with asyncio.Runner() as runner:
                try:
                    return runner.run(self._cancelled_when_told(work))
                finally:
                    loop = runner.get_loop()
                    loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            self.raise_if_stopped()

    def raise_if_stopped(self) -> None:
        if self._told == signal.SIGINT:
            raise KeyboardInterrupt
        if self._told is not None:
            raise RunTerminated

    async def _cancelled_when_told[T](self, work: Coroutine[Any, Any, T]) -> T:
        loop, task = asyncio.get_running_loop(), asyncio.current_task()
        assert task is not None
        self._cancel = lambda: loop.call_soon_threadsafe(task.cancel)
        try:
            if self._told is not None:  # before the loop began
                work.close()
                raise asyncio.CancelledError
            return await work
        finally:
            self._cancel = None


@contextmanager
def stopped_through_the_loop() -> Iterator[StoppableLoop]:
    """For the block, control-C, SIGTERM and SIGHUP stop the work through its event loop. Restored after.

    The block runs its work with the loop it is given. A signal before that loop starts stops the work
    before its first step. One after it has ended lets the block finish, its deletions included, and the
    stop is raised as the block ends. Only the main thread may set a handler; anywhere else the block runs
    as it would without one.
    """
    stoppable = StoppableLoop()
    try:
        previous = {one: signal.signal(one, stoppable.note) for one in _STOPS}
    except ValueError:  # not the main thread
        yield stoppable
        return
    try:
        try:
            yield stoppable
        finally:
            stoppable.raise_if_stopped()
    finally:
        for one, handler in previous.items():
            signal.signal(one, handler)


async def cancelled_on_sigterm[T](on_sigterm: Callable[[], None] | None, work: Coroutine[Any, Any, T]) -> T:
    """Await `work`, with SIGTERM calling `on_sigterm` on the event loop instead of killing the process.

    What `caselist pull` runs under in bucket mode: the handler is the pull's
    :meth:`~debate_core.application.caselist.bucket_run.BucketRun.terminate`, which cancels the run so
    that it is recorded, saves what it may and releases the lock (ADR-0020 (1) 6). `None`, local mode,
    leaves SIGTERM as it was. Where the loop cannot take a signal handler, nothing changes either.
    """
    if on_sigterm is None:
        return await work
    loop = asyncio.get_running_loop()
    try:
        loop.add_signal_handler(signal.SIGTERM, on_sigterm)
    except (NotImplementedError, RuntimeError, ValueError):
        return await work
    try:
        return await work
    finally:
        loop.remove_signal_handler(signal.SIGTERM)
