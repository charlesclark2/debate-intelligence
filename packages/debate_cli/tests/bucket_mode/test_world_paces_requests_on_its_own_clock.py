"""The bucket-mode world paces OpenCaselist's requests on a clock of its own (`v1-e40-t51`).

The OpenCaselist client keeps the data-use policy's minimum interval between the start of any two
requests. On the real monotonic clock, every request in these tests slept that interval, 0.5 s at the
floor settings allow: about half of each test's time, at no CPU. The directory then ran past the bounds
sessions put on it and read as a hang. `conftest.py` gives the client the world's
:class:`PacingClock` instead.

This checks that the pacing is still kept, request by request, and that it is kept on the world's
clock. A client built some other way than `OpenCaselistClient.from_settings` would pace on the real
clock again and leave the world's at zero.
"""

from __future__ import annotations

from typing import Any

import pytest
from tests.fixtures.parse_pipeline.build_parse_world import WEEKS

from debate_cli.exit_codes import ExitCode

World = Any
"""`conftest.py`'s world, which a test module cannot import by name."""

WEEK_1, WEEK_2 = WEEKS[0].snapshot, WEEKS[1].snapshot
MIN_INTERVAL = 0.5
"""`DEBATE_CASELIST__MIN_REQUEST_INTERVAL_SECONDS` in `conftest.py`."""


def test_a_pull_keeps_the_minimum_interval_between_its_requests_on_the_worlds_clock(world: World) -> None:
    world.listing(WEEK_1, WEEK_2)

    pulled = world.pull()

    assert pulled["exit_code"] == ExitCode.OK, pulled
    requests = len(world.site.calls)
    assert requests >= 3, "a listing and two downloads at least"
    # The world's clock moves only when the pacer waits, so every request after the first waited the
    # whole interval on it, and nothing else moved it.
    assert world.pacing.now == pytest.approx(MIN_INTERVAL * (requests - 1))
    assert world.pacing.waited == pytest.approx(world.pacing.now)
