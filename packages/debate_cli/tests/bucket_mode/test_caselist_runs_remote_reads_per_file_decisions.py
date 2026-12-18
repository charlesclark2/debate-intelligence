"""`caselist runs --remote` reads a cloud run's per-file decisions back from the bucket (`v1-e40-t41`).

Through the real application and composition root over `conftest.py`'s world: moto's S3, the
fictional site, the real pipeline. Two weeks are pulled "on the Mac" in local mode and the bucket is
seeded from that directory, as the cutover did; the third week is pulled in bucket mode, as the cloud
task pulls it. That run's decisions about each listed file go to the bucket with its details, and
`caselist runs --remote` gives them back: whole under `--json`, as counts below the table. A run
whose details hold none, the Mac's own and one saved before this build, is read without error and
said to have none recorded.

Every expected decision is written by hand from the world: the site lists the three weeks of
`testcl26`, of which the Mac's run imported the first two, and the one camp file, `512`, tagged
`policy`, which the Mac's run fetched. No test here opens a socket.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

from tests.fixtures.parse_pipeline.build_parse_world import WEEKS

from debate_cli.exit_codes import ExitCode

World = Any
"""`conftest.py`'s world, which a test module cannot import by name."""

WEEK_1, WEEK_2, WEEK_3 = (week.snapshot for week in WEEKS)

THE_CLOUD_RUNS_DECISIONS: Final = {
    "archive_counts": {"already_imported": 2, "download": 1},
    "openev_counts": {"already_imported": 1},
    "archives": [
        {
            "caselist": "testcl26",
            "kind": "WEEKLY",
            "decision": "already_imported",
            "dates": ["2026-09-01", "2026-09-08"],
        },
        {"caselist": "testcl26", "kind": "WEEKLY", "decision": "download", "dates": ["2026-09-15"]},
    ],
    "openev": [{"year": 2026, "event": "POLICY", "decision": "already_imported", "openev_ids": [512]}],
}

PLANTED: Final = ("Tamarack", "TSF-Estuary", "Solvency", "/openev/", ".docx", "openev-512-")
"""The camp file's camp, path and file name, and its inbox name, as the site lists it (`conftest.py`)."""


CLOUD_RUNBOOK: Final = Path(__file__).resolve().parents[4] / "docs" / "runbooks" / "caselist-cloud-run.md"


def flat(text: str) -> str:
    return " ".join(text.split())


def the_cloud_runs_third_week(world: World) -> tuple[str, str]:
    """Weeks one and two on the Mac, the bucket seeded, week three pulled in bucket mode: both run ids."""
    world.listing(WEEK_1, WEEK_2)
    macs = world.pull()
    assert macs["exit_code"] == ExitCode.OK, macs
    world.seed()
    world.clock.advance(timedelta(days=7))
    world.listing(WEEK_1, WEEK_2, WEEK_3)
    clouds = world.pull()
    assert clouds["exit_code"] == ExitCode.OK, clouds
    return macs["data"]["run_id"], clouds["data"]["run_id"]


def runs_remote(world: World) -> tuple[dict[str, Any], str]:
    envelope = world.run("caselist", "runs", "--remote")
    shown = world.invoke("caselist", "runs", "--remote")
    assert envelope["exit_code"] == shown.exit_code == ExitCode.OK, shown.output
    return envelope, flat(shown.output)


def test_runs_remote_gives_back_the_decisions_the_cloud_run_saved(world: World) -> None:
    macs, clouds = the_cloud_runs_third_week(world)

    envelope, shown = runs_remote(world)

    newest, oldest = envelope["data"]["runs"]
    assert (newest["run_id"], oldest["run_id"]) == (clouds, macs)
    assert newest["details"]["decisions"] == THE_CLOUD_RUNS_DECISIONS
    assert newest["decisions_recorded"] is True
    assert (
        f"Run {clouds}: per-file decisions: archives 2 already_imported, 1 download; "
        "OpenEv files 1 already_imported."
    ) in shown


def test_the_decisions_are_saved_with_the_runs_state_in_the_bucket(world: World) -> None:
    """In the details object beside the record and in the details state file the next run restores."""
    _, clouds = the_cloud_runs_third_week(world)

    beside = json.loads(world.body(f"reports/sync-run-details/{clouds[:4]}/{clouds}.json"))
    state = [
        json.loads(line)
        for line in world.body("reports/sync/state/caselist-sync-run-details.jsonl").splitlines()
    ]

    assert beside["decisions"] == THE_CLOUD_RUNS_DECISIONS
    assert [one.get("decisions") for one in state if one["run_id"] == clouds] == [THE_CLOUD_RUNS_DECISIONS]


def test_nothing_the_run_saved_names_the_camp_files_path_name_or_camp(world: World) -> None:
    the_cloud_runs_third_week(world)

    saved = "".join(world.body(key).decode() for key in sorted(world.object_keys("reports/sync")))

    assert [word for word in PLANTED if word in saved] == []


def test_a_mac_run_without_decisions_reads_cleanly_and_is_said_to_have_none_recorded(world: World) -> None:
    """The Mac's local-mode run published its record and details with no decisions."""
    macs, _ = the_cloud_runs_third_week(world)

    envelope, shown = runs_remote(world)

    [oldest] = [one for one in envelope["data"]["runs"] if one["run_id"] == macs]
    assert oldest["details"] is not None
    assert "decisions" not in oldest["details"]
    assert oldest["decisions_recorded"] is False
    assert f"Run {macs}: per-file decisions were not recorded for this run." in shown


OLDER_RUN: Final = "20261007T110005Z"
OLDER_START: Final = datetime(2026, 10, 7, 11, 0, 5, tzinfo=UTC)


def an_older_cloud_run_in_the_bucket(world: World) -> None:
    """A record and details as the cloud image before this task wrote them, put by hand."""
    record = {
        "schema_version": 1,
        "run_id": OLDER_RUN,
        "started_at": OLDER_START.isoformat(),
        "finished_at": (OLDER_START + timedelta(minutes=9)).isoformat(),
        "environment": "dev",
        "mode": "run",
        "caselists": ["testcl26"],
        "outcome": "completed",
        "stages": [],
    }
    details = {
        "schema_version": 1,
        "run_id": OLDER_RUN,
        "stages": [],
        "failure_codes": [],
        "hint": None,
        "parse": None,
        "parsed_stores_owed": [],
        "search_index": None,
        "held_by_request": {},
        "manifests_published": 0,
        "stage_times": [],
        "data_volume": None,
        "bucket_run": {
            "held_by": None,
            "held_until": None,
            "took_over": None,
            "lock_lost": False,
            "restore": None,
            "bundle": "saved",
        },
    }
    key = f"reports/sync-runs/2026/{OLDER_RUN}.json"
    world.client.put_object(Bucket=world.bucket, Key=key, Body=json.dumps(record).encode())
    world.client.put_object(
        Bucket=world.bucket,
        Key=f"reports/sync-run-details/2026/{OLDER_RUN}.json",
        Body=json.dumps(details).encode(),
    )


def test_a_cloud_run_saved_before_decisions_were_kept_reads_cleanly_and_is_said_to_have_none(
    world: World,
) -> None:
    an_older_cloud_run_in_the_bucket(world)
    _, clouds = the_cloud_runs_third_week(world)

    envelope, shown = runs_remote(world)

    by_id = {one["run_id"]: one for one in envelope["data"]["runs"]}
    assert by_id[OLDER_RUN]["details"]["bucket_run"]["bundle"] == "saved", "its details are read, not skipped"
    assert by_id[OLDER_RUN]["decisions_recorded"] is False
    assert by_id[clouds]["decisions_recorded"] is True
    assert f"Run {OLDER_RUN}: per-file decisions were not recorded for this run." in shown


def test_the_runbook_quotes_both_lines_as_the_command_prints_them() -> None:
    runbook = flat(CLOUD_RUNBOOK.read_text(encoding="utf-8"))
    assert "`Run <id>: per-file decisions were not recorded for this run.`" in runbook
    assert "Run 20261111T060012Z: per-file decisions: archives 120 already_imported, 3 download; " in runbook
