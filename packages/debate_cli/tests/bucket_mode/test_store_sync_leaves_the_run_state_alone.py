"""`store sync` leaves the weekly run's lock and state alone, in bucket mode and in local mode (`v1-e40-t27`).

Against moto, over a bucket a real seed and real runs wrote. Before this task a `store sync --pull`
copied `reports/sync/run-lock.json` and the state files under `reports/sync/state/` into the data
directory's `objects/`, and a later `store sync --push --apply` sent those copies back over the cloud
run's. Now neither direction plans anything under `reports/sync/`, in either mode, and the dry run
says how many objects it left there on a line of its own.

moto has no bucket policy, so the deny `v1-e40-t07` put on a blind write of the lock does not refuse
anything here: these tests show what the code does, not what the bucket would stop.
"""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Any, Final

from tests.fixtures.parse_pipeline.build_parse_world import WEEKS

from debate_cli.exit_codes import ExitCode
from debate_core.application.caselist.run_lock import RUN_LOCK_KEY

World = Any
"""`conftest.py`'s world, which a test module cannot import by name."""

WEEK_1, WEEK_2, WEEK_3 = (week.snapshot for week in WEEKS)
RUN_STATE_PREFIX: Final = "reports/sync/"


def the_run_line(count: int) -> str:
    return (
        f"RUN LOCK AND STATE: {count} object(s) under reports/sync/ left as they are on both sides. store "
        "sync never moves the weekly run's lock or its state: the run and its seed write them."
    )


def seeded_with_two_weeks(world: World) -> None:
    """The Mac's run, then the cutover's seed: the bucket holds a free lock and the state files."""
    world.listing(WEEK_1, WEEK_2)
    assert world.pull()["exit_code"] == ExitCode.OK
    world.seed()


def the_cloud_runs_a_week_later(world: World) -> None:
    world.clock.advance(timedelta(days=7))
    world.listing(WEEK_1, WEEK_2, WEEK_3)
    pulled = world.pull()
    assert pulled["exit_code"] == ExitCode.OK, pulled


def run_state_in_the_bucket(world: World) -> dict[str, str]:
    """Every current object under `reports/sync/` but the lock, by its entity tag."""
    return {
        key: etag
        for key, etag in world.everything().items()
        if key.startswith(RUN_STATE_PREFIX) and key != RUN_LOCK_KEY
    }


def lock_versions(world: World) -> list[str]:
    return [str(version["VersionId"]) for version in world.versions(RUN_LOCK_KEY)]


def lock_holder_of(world: World, version_id: str) -> str | None:
    body = world.client.get_object(Bucket=world.bucket, Key=RUN_LOCK_KEY, VersionId=version_id)["Body"].read()
    holder = json.loads(body).get("holder")
    return holder["command"] if holder else None


def flattened(text: str) -> str:
    return " ".join(text.split())


def test_in_bucket_mode_a_push_after_a_pull_leaves_the_buckets_lock_and_state_files_as_they_were(
    world: World,
) -> None:
    """This machine pulls `reports/`, the cloud run runs a week later, this machine pushes `reports/`.

    The push holds the lock while it writes, as every bucket writer does in bucket mode: its own take and
    release are the only versions of the lock it adds, and every state file keeps its entity tag.
    """
    seeded_with_two_weeks(world)
    pulled = world.run("store", "sync", "--pull", "--apply", "--prefix", "reports/")
    assert pulled["exit_code"] == ExitCode.OK, pulled
    the_cloud_runs_a_week_later(world)
    state_before = run_state_in_the_bucket(world)
    versions_before = set(lock_versions(world))
    held = len(world.object_keys(RUN_STATE_PREFIX))

    pushed = world.run("store", "sync", "--apply", "--prefix", "reports/")

    assert pushed["exit_code"] == ExitCode.OK, pushed
    assert pushed["data"]["skipped_reasons"]["run_lock_and_state"]["count"] == held
    assert run_state_in_the_bucket(world) == state_before
    added = [version for version in lock_versions(world) if version not in versions_before]
    assert sorted({lock_holder_of(world, version) for version in added}, key=str) == [
        None,
        "store sync --push",
    ]
    assert world.lock()["state"] == "free"


def test_in_bucket_mode_the_dry_run_counts_what_it_left_under_reports_sync_either_way(world: World) -> None:
    seeded_with_two_weeks(world)
    held = len(world.object_keys(RUN_STATE_PREFIX))
    assert held > 1, "the seed wrote the lock and the state files"

    for direction in ((), ("--pull",)):
        result = world.invoke("store", "sync", "--prefix", "reports/", *direction)
        assert result.exit_code == ExitCode.OK, result.output
        assert the_run_line(held) in flattened(result.stdout)


def test_in_local_mode_a_pull_brings_nothing_under_reports_sync_down_and_the_push_plans_none_of_it(
    world: World,
) -> None:
    """On a seeded bucket in local mode the push is refused for its lock (`v1-e40-t04`); its plan and the
    pull, which writes only to this machine, still leave `reports/sync/` out."""
    seeded_with_two_weeks(world)
    world.mode("local")
    world.use(world.root / "a-second-machine")
    held = len(world.object_keys(RUN_STATE_PREFIX))

    pulled = world.run("store", "sync", "--pull", "--apply", "--prefix", "reports/")
    planned = world.run("store", "sync", "--prefix", "reports/")

    assert pulled["exit_code"] == ExitCode.OK, pulled
    assert pulled["data"]["skipped_reasons"]["run_lock_and_state"]["count"] == held
    assert pulled["data"]["transferred"] > 0, "the other reports came down"
    assert not (world.data_dir / "objects" / "reports" / "sync").exists()
    assert planned["data"]["skipped_reasons"]["run_lock_and_state"]["count"] == held
    assert planned["data"]["counts"]["would_delete"] == 0
