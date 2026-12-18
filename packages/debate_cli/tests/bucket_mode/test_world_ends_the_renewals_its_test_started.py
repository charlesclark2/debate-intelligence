"""The bucket-mode world ends every run-lock renewal its test started (`v1-e40-t51`).

A run lock renews its lease on a daemon thread until it is released. A test that plays a runner
killed before its release (`test_bucket_mode_kills.py`'s run killed after its last write) left that
thread running: unlike a killed process, a test's process goes on. Five real minutes later the
thread renewed through the dead test's S3 client in whichever test the process was running then,
which pytest reported as that test's unhandled thread exception. `conftest.py`'s world now ends every
renewal its test started, as a process's end does.
"""

from __future__ import annotations

import threading
from typing import Any

import pytest
from tests.fixtures.parse_pipeline.build_parse_world import WEEKS

from debate_cli.exit_codes import ExitCode
from debate_core.application.caselist.bucket_run import BucketRun

World = Any
"""`conftest.py`'s world, which a test module cannot import by name."""

WEEK_1 = WEEKS[0].snapshot


class Died(BaseException):
    """The runner is gone before its release; nothing catches it."""


def renewals() -> list[threading.Thread]:
    return [thread for thread in threading.enumerate() if thread.name == "run-lock-renewal"]


def test_a_renewal_left_running_by_a_runner_killed_before_its_release_ends_with_the_world(
    world: World,
) -> None:
    world.listing(WEEK_1)
    assert world.pull()["exit_code"] == ExitCode.OK
    world.seed()
    assert not renewals(), "a released lock renews nothing"

    async def died_before_the_release(self: BucketRun) -> None:
        raise Died

    with pytest.MonkeyPatch.context() as dying:
        dying.setattr(BucketRun, "finish", died_before_the_release)
        with pytest.raises(Died):
            world.invoke("--json", "caselist", "pull", "--caselist", "testcl26")

    assert world.lock()["state"] == "held", "a dead runner released nothing"
    left = renewals()
    assert len(left) == 1, "the dead runner's renewal is still running"

    world.end_renewals()

    assert not left[0].is_alive()
    assert not renewals()
