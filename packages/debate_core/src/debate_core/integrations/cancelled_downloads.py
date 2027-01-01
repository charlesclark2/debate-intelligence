"""A download to a file runs in a thread, and a cancelled one waits for that thread (`v1-e32-t74`).

Cancelling a coroutine doesn't stop a thread it waits for. A command that is stopped deletes the folder it
downloads into, and the thread then made that folder again and wrote its file: a manifest that names schools
could stay in the Mac's temporary folder. So every download from S3 to a file goes through
:func:`download_in_a_thread`, which passes a cancel on only once its thread has ended.

A signal raised while asyncio closes its loop (a second SIGTERM) ends the wait, and the command, at once. The
thread therefore holds on to its caller: a `TemporaryDirectory` the caller is inside is then deleted after the
thread has ended, and not before.

The wait has no limit, because any limit would leave the file behind again. On a dead network it lasts as
long as botocore keeps trying.
"""

from __future__ import annotations

import asyncio
import contextvars
from collections.abc import Callable
from concurrent.futures import Executor, Future
from typing import Final

__all__ = ["LONG_WAIT_SECONDS", "download_in_a_thread"]

LONG_WAIT_SECONDS: Final = 5.0
"""How long a cancelled download is waited for before `on_long_wait` is called."""


async def download_in_a_thread[T](
    download: Callable[[], T],
    *,
    threads: Executor | None = None,
    on_long_wait: Callable[[], None] | None = None,
) -> T:
    """Run `download` in a thread, as :func:`asyncio.to_thread` does, and never return before it has ended.

    Its result and its errors are the caller's, unchanged. When the caller is cancelled, or a signal raises
    here, the thread is waited for first, however many more cancels arrive, and the caller then gets that
    cancel, even if the download itself failed meanwhile. A download no thread has begun is dropped, not
    waited for.

    Args:
        threads: The pool to run on; the event loop's own when `None`.
        on_long_wait: Called on the event loop once a cancelled download has been waited for
            :data:`LONG_WAIT_SECONDS`. Each download calls it, so a listener that speaks once counts.
    """
    # Not the executor's own future: a signal raised while the thread starts means it is never returned.
    thread: Future[None] = Future()
    caller = [asyncio.current_task()]

    def run() -> T:
        if not thread.set_running_or_notify_cancel():
            raise asyncio.CancelledError
        try:
            return download()
        finally:
            thread.set_result(None)
            caller.clear()

    try:
        return await asyncio.get_running_loop().run_in_executor(threads, contextvars.copy_context().run, run)
    except BaseException:
        if not thread.cancel():
            await _ended(thread, on_long_wait)
        raise


async def _ended(thread: Future[None], on_long_wait: Callable[[], None] | None) -> None:
    """Wait for the thread, whatever cancels arrive meanwhile."""
    if thread.done():
        return
    ended = asyncio.wrap_future(thread)
    notice = None
    if on_long_wait is not None:
        notice = asyncio.get_running_loop().call_later(LONG_WAIT_SECONDS, on_long_wait)
    try:
        while not thread.done():
            try:
                await asyncio.wait((ended,))
            except asyncio.CancelledError:
                continue
    finally:
        if notice is not None:
            notice.cancel()
