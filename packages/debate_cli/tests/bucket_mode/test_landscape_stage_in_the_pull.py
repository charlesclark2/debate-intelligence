"""The weekly pull builds the landscape reports in bucket mode, from the bucket's state (`v1-e40-t19`).

Through `caselist pull` against the real composition root, moto's bucket and the fictional parse world
(`conftest.py`). The landscape configuration is a small one written here for the world's caselist, put
where the stage reads the build's own (`this_builds_landscape_config`), since the checkout's topics put
`testcl26` on no topic. Every name in it is invented.

The PM's ruling of 2026-11-25: the stage runs only in bucket mode, skips with a current reason (the
setting named, a bucket never seeded, a caselist on no topic), publishes from the cache the bucket keeps
so a second week on a fresh volume places only what is new, and is built with no model stage.
"""

from __future__ import annotations

import asyncio
import json
from datetime import timedelta
from pathlib import Path
from typing import Any, Final

import pytest

from debate_cli.build_info import settings_loader
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode
from debate_core.application.caselist.landscape_stage import (
    LANDSCAPE_NEEDS_BUCKET_MODE,
    LANDSCAPE_TURNED_OFF,
    WeeklyLandscapeStage,
)
from debate_core.application.landscape_run import (
    LandscapeModelMode,
    LandscapeRequestRefused,
    LandscapeRunRequest,
)

from .conftest import CASELIST, WEEK_1, WEEK_2, WEEK_3, World

STATE: Final = f"reports/sync/landscape/{CASELIST}/"
TOPIC: Final = "ld-fictional-topic"

TOPICS: Final = f"""\
schema_version: 1
topics:
  - id: {TOPIC}
    event: LD
    resolution: Resolved, invented for a test.
    taxonomy_version: 1.0.0
    caselists:
      - {{caselist: {CASELIST}, from: 2026-08-01, to: 2026-12-31}}
"""

TAXONOMY: Final = f"""\
schema_version: 1
topic_id: {TOPIC}
taxonomy_version: 1.0.0
event: LD
positions:
  - {{id: estuary-aff, label: Estuary, kind: aff, side: aff, aliases: [estuary]}}
"""


@pytest.fixture
def landscape_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A landscape configuration putting the world's caselist on a topic, as the build's own."""
    config = tmp_path / "landscape-config"
    (config / "taxonomies").mkdir(parents=True)
    (config / "topics.yaml").write_text(TOPICS, encoding="utf-8")
    (config / "taxonomies" / f"{TOPIC}.yaml").write_text(TAXONOMY, encoding="utf-8")
    monkeypatch.setattr("debate_cli.options.landscape_config.this_builds_landscape_config", lambda: config)
    return config


def landscape_of(envelope: dict[str, Any]) -> dict[str, Any]:
    return next(one for one in envelope["data"]["stages"] if one["stage"] == "landscape")


def week_one_on_the_mac_then_seeded(world: World) -> None:
    """Week one pulled on the Mac, in local mode, and the run's state seeded into the bucket."""
    world.listing(WEEK_1)
    on_the_mac = world.pull()
    assert on_the_mac["exit_code"] == ExitCode.OK, on_the_mac
    assert landscape_of(on_the_mac)["reason"] == LANDSCAPE_NEEDS_BUCKET_MODE
    world.seed()


def a_cloud_run(world: World, tmp_path: Path, name: str, *weeks: Any) -> dict[str, Any]:
    """A week later, the cloud run on its own empty volume."""
    world.clock.advance(timedelta(days=7))
    world.listing(*weeks)
    world.use(tmp_path / name)
    pulled = world.pull()
    assert pulled["exit_code"] == ExitCode.OK, pulled
    return pulled


def landscape_details(world: World) -> list[dict[str, Any]]:
    _, details = world.last_record()
    return details["landscape"]["caselists"]


# ------------------------------------------------------------------------------------------------
# Skipped, and why
# ------------------------------------------------------------------------------------------------


def test_a_pull_before_the_landscape_seed_skips_the_stage_naming_the_seed(
    world: World, tmp_path: Path, landscape_config: Path
) -> None:
    week_one_on_the_mac_then_seeded(world)

    pulled = a_cloud_run(world, tmp_path, "cloud-1", WEEK_1, WEEK_2)

    stage = landscape_of(pulled)
    assert stage["outcome"] == "skipped"
    assert stage["reason"] == f"{CASELIST}: " + (
        "the bucket holds no landscape state yet; seed it once from the Mac with "
        "`debate-research landscape state seed`"
    )
    assert world.object_keys("reports/landscape/") == set()
    assert [one["outcome"] for one in landscape_details(world)] == ["skipped"]


def test_with_the_setting_off_the_stage_is_skipped_naming_the_setting(
    world: World, tmp_path: Path, landscape_config: Path
) -> None:
    week_one_on_the_mac_then_seeded(world)
    world.monkeypatch.setenv("DEBATE_CASELIST__BUILD_LANDSCAPE_REPORTS", "false")

    stage = landscape_of(a_cloud_run(world, tmp_path, "cloud-1", WEEK_1, WEEK_2))

    assert (stage["outcome"], stage["reason"]) == ("skipped", LANDSCAPE_TURNED_OFF)
    assert "DEBATE_CASELIST__BUILD_LANDSCAPE_REPORTS" in stage["reason"]


def test_a_caselist_the_builds_topics_put_on_no_topic_is_skipped_saying_so(
    world: World, tmp_path: Path
) -> None:
    """The checkout's own `config/landscape/`, where `testcl26` is on no topic."""
    week_one_on_the_mac_then_seeded(world)
    assert world.run("landscape", "state", "seed", "--execute")["exit_code"] == ExitCode.OK

    stage = landscape_of(a_cloud_run(world, tmp_path, "cloud-1", WEEK_1, WEEK_2))

    assert (stage["outcome"], stage["reason"]) == (
        "skipped",
        f"{CASELIST} on 2026-09-08 is on no topic in topics.yaml",
    )
    assert "has not shipped" not in json.dumps(stage)


# ------------------------------------------------------------------------------------------------
# Published, classify-once across weeks
# ------------------------------------------------------------------------------------------------


def test_the_cloud_run_publishes_the_report_and_keeps_the_landscape_state_in_the_bucket(
    world: World, tmp_path: Path, landscape_config: Path
) -> None:
    week_one_on_the_mac_then_seeded(world)
    assert world.run("landscape", "state", "seed", "--execute")["exit_code"] == ExitCode.OK

    pulled = a_cloud_run(world, tmp_path, "cloud-1", WEEK_1, WEEK_2)

    stage = landscape_of(pulled)
    assert stage["outcome"] == "completed", stage
    assert "taxonomy 1.0.0, overrides " in stage["reason"]
    assert any(key.startswith(f"reports/landscape/{CASELIST}/2026-09-08/") for key in world.object_keys())
    assert f"{STATE}classifications.jsonl" in world.object_keys(STATE)
    assert {
        f"{STATE}review/{TOPIC}-review-queue.csv",
        f"{STATE}review/{TOPIC}-placements.csv",
    } <= world.object_keys(STATE)
    (one,) = landscape_details(world)
    assert (one["outcome"], one["taxonomy_version"], one["model_calls"]) == ("published", "1.0.0", 0)
    assert one["misses"] == one["lookups"] > 0
    assert one["cache_entries_saved"] == one["lookups"]


def test_a_second_cloud_week_places_only_what_the_bucket_cache_lacks(
    world: World, tmp_path: Path, landscape_config: Path
) -> None:
    week_one_on_the_mac_then_seeded(world)
    assert world.run("landscape", "state", "seed", "--execute")["exit_code"] == ExitCode.OK
    a_cloud_run(world, tmp_path, "cloud-1", WEEK_1, WEEK_2)
    (first,) = landscape_details(world)

    a_cloud_run(world, tmp_path, "cloud-2", WEEK_1, WEEK_2, WEEK_3)

    (second,) = landscape_details(world)
    assert second["outcome"] == "published", second
    assert second["cache_entries_restored"] == first["cache_entries_saved"]
    assert second["hits"] == first["lookups"], "every key the first week placed comes from the cache"
    assert second["misses"] == second["lookups"] - first["lookups"]
    assert second["cache_entries_saved"] == first["cache_entries_saved"] + second["misses"]
    _, probe = world.last_record()
    blobs = world.data_dir / "blobs" / "sha256"
    manifests = (world.data_dir / "objects" / "manifests" / CASELIST).glob("*.jsonl")
    named = {
        json.loads(line)["sha256"]
        for manifest in manifests
        for line in manifest.read_text(encoding="utf-8").splitlines()
        if line.strip() and json.loads(line).get("sha256")
    }
    held = {path.name for path in blobs.rglob("*") if path.is_file()}
    assert named and named <= held | unparsable(world), (
        "every parsable source the report reads is on the volume"
    )


def test_every_cloud_week_refills_the_text_caches_and_records_each_phases_seconds(
    world: World, tmp_path: Path, landscape_config: Path
) -> None:
    """The PM's ruling of 2026-12-03: each fresh volume refills the text caches (ruling 2 (a)), and the
    run's details keep that refill's seconds apart from the fetch, the placement and the publish, so the
    first dev week after the seed records ruling 2's bound. A cold week shows as every key placed."""
    week_one_on_the_mac_then_seeded(world)
    assert world.run("landscape", "state", "seed", "--execute")["exit_code"] == ExitCode.OK
    phases = ("fetch_seconds", "text_caches_seconds", "placement_seconds", "publish_seconds")

    weeks: list[dict[str, Any]] = []
    for name, listed in (("cloud-1", (WEEK_1, WEEK_2)), ("cloud-2", (WEEK_1, WEEK_2, WEEK_3))):
        volume = tmp_path / name
        assert not (volume / "landscape" / "plan_texts").exists(), "a fresh volume has no text caches"
        a_cloud_run(world, tmp_path, name, *listed)
        (one,) = landscape_details(world)
        weeks.append(one)

    for one in weeks:
        assert one["outcome"] == "published", one
        assert all(isinstance(one[phase], float) for phase in phases), one
        assert one["text_caches_seconds"] > 0, "the refill is timed on every fresh volume"
        assert one["total_seconds"] >= sum(one[phase] for phase in phases) - 0.05, one
    cold, warm = weeks
    assert cold["misses"] == cold["lookups"] > 0, "the first week after an empty seed places every key"
    assert warm["misses"] < warm["lookups"]


# ------------------------------------------------------------------------------------------------
# No model stage
# ------------------------------------------------------------------------------------------------


def test_the_stages_run_has_no_model_stage_and_refuses_a_model_mode(
    world: World, landscape_config: Path
) -> None:
    """A planted request for `replay` or `live` is refused at classification, and no model is reached."""
    week_one_on_the_mac_then_seeded(world)
    stage, reason = ServiceContainer(settings_loader=settings_loader()).weekly_landscape_stage()

    assert isinstance(stage, WeeklyLandscapeStage) and reason is None
    assert stage._fetch_sources is not None, "the raw sources a volume lacks are fetched"  # pyright: ignore[reportPrivateUsage]
    for mode in (LandscapeModelMode.REPLAY, LandscapeModelMode.LIVE):
        with pytest.raises(LandscapeRequestRefused, match="needs a model stage"):
            asyncio.run(stage._runner.run(LandscapeRunRequest(caselist=CASELIST, model_mode=mode)))  # pyright: ignore[reportPrivateUsage]
    assert world.object_keys("reports/landscape/") == set()


def unparsable(world: World) -> set[str]:
    """The digests of sources no report reads (the PDF and the `.doc`), which nothing fetches."""
    found: set[str] = set()
    for manifest in (world.data_dir / "objects" / "manifests" / CASELIST).glob("*.jsonl"):
        for line in manifest.read_text(encoding="utf-8").splitlines():
            row = json.loads(line) if line.strip() else {}
            if row.get("sha256") and not str(row.get("path", "")).lower().endswith(".docx"):
                found.add(row["sha256"])
    return found
