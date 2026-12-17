"""The OpenCaselist client in a CLI test paces its requests on a clock of the test's (`v1-e40-t53`).

The client keeps the data-use policy's minimum interval between the start of any two requests
(`docs/policies/caselist-data-use.md`), 0.5 s at the floor settings allow, and its rolling download
window. On the real monotonic clock every request after a command's first slept that interval: 81 s
of the four `commands/test_caselist_pull*.py` and `test_caselist_runs.py` files' 92 s, and about
half of every bucket-mode test before `v1-e40-t51` moved that folder onto :class:`PacingClock`.

:func:`pace_opencaselist_on_a_test_clock` builds every client a test's commands build on one
:class:`PacingClock`, through `OpenCaselistClient.from_settings`, the one place the composition root
builds it, and its existing `clock` and `sleep` parameters. The pacer still does its arithmetic on
every request and the transport still waits between retries; each wait moves the test's clock on
instead of sleeping. No product code is replaced.

Every test module that turns the OpenCaselist API on and makes two requests in one command takes it,
in a `pacing` fixture its installation requests, and keeps a guard test that a pull's waits land on
the test's clock.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import pytest

from debate_core.integrations.opencaselist import OpenCaselistClient

__all__ = ["PacingClock", "pace_opencaselist_on_a_test_clock"]


@dataclass
class PacingClock:
    """The monotonic seconds the OpenCaselist client paces its requests by, moved on by its own waits.

    The pacer still keeps the policy's minimum interval and download window between every two
    requests, and the transport still waits between retries; each wait moves this clock on instead of
    sleeping. `waited` is the seconds asked for, which the real clock would have slept.
    """

    now: float = 0.0
    waited: float = 0.0

    def __call__(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.now += max(seconds, 0.0)
        self.waited += max(seconds, 0.0)
        await asyncio.sleep(0)


def pace_opencaselist_on_a_test_clock(monkeypatch: pytest.MonkeyPatch) -> PacingClock:
    """Build every OpenCaselist client of this test on one :class:`PacingClock`, and return it."""
    pacing = PacingClock()
    built = OpenCaselistClient.from_settings

    def paced_by_the_test(settings: Any, **arguments: Any) -> OpenCaselistClient:
        return built(settings, **arguments, clock=pacing, sleep=pacing.sleep)

    monkeypatch.setattr(OpenCaselistClient, "from_settings", paced_by_the_test)
    return pacing
