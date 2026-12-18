"""`landscape state seed` and `landscape review fetch` against moto's bucket (`v1-e40-t19`).

The PM's ruling of 2026-11-25, 1 and 5: one seed command that refuses a seeded bucket unless told to
replace it, a dry run before it, and a read-only fetch of the coach's files into a folder outside any
checkout. The landscape files written here are invented: a cache line of a made-up fingerprint and a
queue of one invented heading.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Final

from debate_cli.exit_codes import ExitCode

from .conftest import World

CASELIST: Final = "hspolicy26"
TOPIC: Final = "policy-2026-27-nhi"
STATE: Final = f"reports/sync/landscape/{CASELIST}/"
MARKER: Final = "reports/sync/landscape/seeded.json"


def a_cache_line(word: str) -> str:
    return json.dumps(
        {
            "item_fingerprint": hashlib.sha256(word.encode()).hexdigest(),
            "override_digest": "none",
            "prompt_version": "none",
            "taxonomy_version": "1.5.1",
            "topic_id": TOPIC,
            "result": {
                "confidence": 0.0,
                "method": None,
                "model_id": None,
                "position_id": None,
                "prompt_id": None,
                "prompt_version": "none",
                "rationale": "it sits under no heading",
                "role": None,
                "taxonomy_version": "1.5.1",
            },
        }
    )


def the_macs_landscape_state(world: World, *words: str) -> None:
    landscape = world.data_dir / "landscape"
    (landscape / "classifications").mkdir(parents=True, exist_ok=True)
    (landscape / "classifications" / f"{CASELIST}.jsonl").write_text(
        "".join(a_cache_line(word) + "\n" for word in words), encoding="utf-8"
    )
    review = landscape / "review" / CASELIST
    review.mkdir(parents=True, exist_ok=True)
    (review / f"{TOPIC}-review-queue.csv").write_text(
        "normalized_heading,decision\nframing,\n", encoding="utf-8"
    )


def in_bucket_mode(world: World) -> None:
    world.monkeypatch.setenv("DEBATE_CASELIST__SYNC_CASELISTS", json.dumps([CASELIST]))
    world.mode("bucket")
    world.client.put_object(
        Bucket=world.bucket,
        Key="reports/sync/run-lock.json",
        Body=json.dumps(
            {
                "format_version": 1,
                "home_environment": "dev",
                "state": "free",
                "holder": None,
                "acquired_at": None,
                "renewed_at": None,
                "lease_expires_at": None,
                "took_over_from": None,
            }
        ).encode(),
    )


# ------------------------------------------------------------------------------------------------
# The seed
# ------------------------------------------------------------------------------------------------


def test_the_seed_dry_run_counts_and_writes_nothing(world: World) -> None:
    the_macs_landscape_state(world, "alpha", "beta")
    in_bucket_mode(world)
    before = world.everything()

    planned = world.run("landscape", "state", "seed")

    assert planned["exit_code"] == ExitCode.OK, planned
    assert planned["data"]["written"] is False
    assert planned["data"]["caselists"] == [
        {"caselist": CASELIST, "cache_entries": 2, "acceptances": 0, "review_files": 1}
    ]
    assert world.everything() == before


def test_the_seed_copies_the_state_up_marks_the_bucket_and_refuses_a_second_time(world: World) -> None:
    the_macs_landscape_state(world, "alpha", "beta")
    in_bucket_mode(world)

    seeded = world.run("landscape", "state", "seed", "--execute")

    assert seeded["exit_code"] == ExitCode.OK, seeded
    assert world.object_keys("reports/sync/landscape/") == {
        MARKER,
        f"{STATE}classifications.jsonl",
        f"{STATE}review/{TOPIC}-review-queue.csv",
    }
    before = world.everything()

    again = world.run("landscape", "state", "seed", "--execute")

    assert again["exit_code"] == ExitCode.DOMAIN_FAILURE, again
    assert again["error"]["code"] == "LANDSCAPE_STATE_ALREADY_SEEDED"
    assert "--replace" in again["error"]["message"]
    assert world.everything() == before


def test_the_seed_with_replace_puts_this_machines_state_in_place(world: World) -> None:
    the_macs_landscape_state(world, "alpha", "beta")
    in_bucket_mode(world)
    assert world.run("landscape", "state", "seed", "--execute")["exit_code"] == ExitCode.OK
    the_macs_landscape_state(world, "gamma")

    replaced = world.run("landscape", "state", "seed", "--execute", "--replace")

    assert replaced["exit_code"] == ExitCode.OK, replaced
    assert replaced["data"]["already_seeded"] is True
    assert world.body(f"{STATE}classifications.jsonl").count(b"\n") == 1


def test_the_seed_refuses_local_mode(world: World) -> None:
    the_macs_landscape_state(world, "alpha")

    refused = world.run("landscape", "state", "seed", "--execute")

    assert refused["exit_code"] == ExitCode.DOMAIN_FAILURE, refused
    assert refused["error"]["code"] == "RUN_STATE_IS_LOCAL"
    assert world.object_keys() == set()


# ------------------------------------------------------------------------------------------------
# The coach's files
# ------------------------------------------------------------------------------------------------


def test_review_fetch_copies_the_queue_and_writes_nothing_to_the_bucket(world: World, tmp_path: Path) -> None:
    the_macs_landscape_state(world, "alpha")
    in_bucket_mode(world)
    assert world.run("landscape", "state", "seed", "--execute")["exit_code"] == ExitCode.OK
    before = world.everything()
    coach = tmp_path / "coach-review"

    fetched = world.run("landscape", "review", "fetch", "--caselist", CASELIST, "--into", str(coach))

    assert fetched["exit_code"] == ExitCode.OK, fetched
    assert fetched["data"]["files"] == [f"{TOPIC}-review-queue.csv"]
    assert (coach / f"{TOPIC}-review-queue.csv").read_text(encoding="utf-8").endswith("framing,\n")
    assert world.everything() == before
    assert str(tmp_path) not in json.dumps(fetched), "the folder is named by the operator, never echoed"


def test_review_fetch_refuses_a_folder_inside_a_checkout(world: World, tmp_path: Path) -> None:
    in_bucket_mode(world)
    checkout = tmp_path / "checkout"
    (checkout / "config" / "profiles").mkdir(parents=True)

    refused = world.run(
        "landscape", "review", "fetch", "--caselist", CASELIST, "--into", str(checkout / "review")
    )

    assert refused["exit_code"] == ExitCode.USAGE_ERROR, refused
    assert refused["error"]["code"] == "REVIEW_FOLDER_REFUSED"
    assert not (checkout / "review").exists()
