"""The landscape's state in the run's bucket: the seed, the restore, the save and its guard (`v1-e40-t19`).

The PM's ruling of 2026-11-25, 1: the state lives in the bucket under `reports/`, outside the run-state
bundle, seeded once from the Mac by a command that refuses a seeded bucket unless told to replace it; a
save that would leave fewer cache entries than were restored is refused unless a taxonomy move explains
them; and the keys name no environment. The bucket here is the filesystem store, which passes the same
contract as S3's. Every cache line is invented: a fingerprint is a digest of a made-up word.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from debate_core.application.caselist.landscape_state import (
    LANDSCAPE_STATE_PREFIX,
    SEEDED_MARKER_KEY,
    LandscapeBucketState,
    LandscapeCacheWouldShrink,
    LandscapeStateAlreadySeeded,
    LandscapeStateLayout,
    LandscapeStateNotSeeded,
    landscape_state_key,
)
from debate_core.application.ports.evidence_store import ObjectInfo
from debate_core.integrations.landscape.classification_store import (
    LocalClassificationStore,
    classification_cache_path,
    review_directory,
)
from debate_core.integrations.local import FsEvidenceObjectStore

CASELIST = "synthetic26"
TOPIC = "policy-synthetic-topic"
SEEDED_AT = datetime(2026, 11, 26, 15, 0, tzinfo=UTC)


class CountingBucket(FsEvidenceObjectStore):
    """The filesystem store, counting its uploads, and failing the upload of one key when told to."""

    def __init__(self, root: Path) -> None:
        super().__init__(root)
        self.puts: list[str] = []
        self.refuse: str | None = None

    async def put_file(self, key: str, source: Path) -> ObjectInfo:
        if key == self.refuse:
            raise OSError("the upload was cut off")
        self.puts.append(key)
        return await super().put_file(key, source)


def _line(word: str, *, version: str = "1.0.0", topic: str = TOPIC) -> str:
    return json.dumps(
        {
            "item_fingerprint": hashlib.sha256(word.encode()).hexdigest(),
            "override_digest": "none",
            "prompt_version": "none",
            "taxonomy_version": version,
            "topic_id": topic,
            "result": {
                "confidence": 0.0,
                "method": None,
                "model_id": None,
                "position_id": None,
                "prompt_id": None,
                "prompt_version": "none",
                "rationale": "no heading over it is an alias or an override",
                "role": None,
                "taxonomy_version": version,
            },
        },
        sort_keys=True,
    )


def write_cache(data_dir: Path, *words: str, version: str = "1.0.0") -> Path:
    path = classification_cache_path(data_dir, CASELIST)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(_line(word, version=version) + "\n" for word in words), encoding="utf-8")
    return path


def acceptances_path(data_dir: Path) -> Path:
    return data_dir / "landscape" / "scan-acceptances" / f"{CASELIST}.jsonl"


def state_over(data_dir: Path, bucket: FsEvidenceObjectStore) -> LandscapeBucketState:
    return LandscapeBucketState(
        bucket=bucket,
        layout=LandscapeStateLayout(
            cache=lambda caselist: classification_cache_path(data_dir, caselist),
            acceptances=lambda caselist: data_dir / "landscape" / "scan-acceptances" / f"{caselist}.jsonl",
            review=lambda caselist: review_directory(data_dir, caselist),
        ),
        classifications=LocalClassificationStore(data_dir),
        clock=lambda: SEEDED_AT,
    )


@pytest.fixture
def bucket(tmp_path: Path) -> CountingBucket:
    return CountingBucket(tmp_path / "bucket")


@pytest.fixture
def mac(tmp_path: Path) -> Path:
    """The Mac's data directory, holding a cache of three entries, an acceptance and a review queue."""
    data_dir = tmp_path / "mac"
    write_cache(data_dir, "alpha", "beta", "gamma")
    acceptances = acceptances_path(data_dir)
    acceptances.parent.mkdir(parents=True)
    acceptances.write_text('{"digest": "' + "0" * 64 + '"}\n', encoding="utf-8")
    review = review_directory(data_dir, CASELIST)
    review.mkdir(parents=True)
    (review / f"{TOPIC}-review-queue.csv").write_text(
        "normalized_heading,decision\nframing,\n", encoding="utf-8"
    )
    (review / f"{TOPIC}-placements.csv").write_text(
        "normalized_heading,decision\nspending da,\n", encoding="utf-8"
    )
    return data_dir


async def seeded(mac: Path, bucket: CountingBucket) -> None:
    await state_over(mac, bucket).seed([CASELIST], replace=False)
    bucket.puts.clear()


# ------------------------------------------------------------------------------------------------
# The seed
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_seed_plan_counts_what_it_would_copy_and_writes_nothing(
    mac: Path, bucket: CountingBucket
) -> None:
    plan = await state_over(mac, bucket).plan_seed([CASELIST, "hspf26"])

    assert [
        (one.caselist, one.cache_entries, one.acceptances, one.review_files) for one in plan.caselists
    ] == [(CASELIST, 3, 1, 2)], "a caselist with no state on this machine is left out"
    assert (plan.already_seeded, plan.written) == (False, False)
    assert bucket.puts == []


@pytest.mark.anyio
async def test_a_seed_copies_each_file_up_and_writes_the_marker_last(
    mac: Path, bucket: CountingBucket
) -> None:
    plan = await state_over(mac, bucket).seed([CASELIST], replace=False)

    assert plan.written
    assert bucket.puts[-1] == SEEDED_MARKER_KEY
    assert sorted(bucket.puts[:-1]) == sorted(
        [
            f"{LANDSCAPE_STATE_PREFIX}{CASELIST}/classifications.jsonl",
            f"{LANDSCAPE_STATE_PREFIX}{CASELIST}/scan-acceptances.jsonl",
            f"{LANDSCAPE_STATE_PREFIX}{CASELIST}/review/{TOPIC}-placements.csv",
            f"{LANDSCAPE_STATE_PREFIX}{CASELIST}/review/{TOPIC}-review-queue.csv",
        ]
    )
    marker = json.loads(bucket.path_for(SEEDED_MARKER_KEY).read_text(encoding="utf-8"))
    assert marker == {
        "caselists": {CASELIST: 3},
        "replaced": False,
        "schema": 1,
        "seeded_at": SEEDED_AT.isoformat(),
    }


@pytest.mark.anyio
async def test_a_second_seed_is_refused_and_writes_nothing(mac: Path, bucket: CountingBucket) -> None:
    await seeded(mac, bucket)

    with pytest.raises(LandscapeStateAlreadySeeded):
        await state_over(mac, bucket).seed([CASELIST], replace=False)

    assert bucket.puts == []


@pytest.mark.anyio
async def test_a_seed_with_replace_puts_this_machines_state_in_place(
    mac: Path, bucket: CountingBucket
) -> None:
    await seeded(mac, bucket)
    write_cache(mac, "delta")

    plan = await state_over(mac, bucket).seed([CASELIST], replace=True)

    assert (plan.already_seeded, plan.written) == (True, True)
    cache = bucket.path_for(landscape_state_key(CASELIST, "classifications.jsonl")).read_text(
        encoding="utf-8"
    )
    assert cache.count("\n") == 1
    assert json.loads(bucket.path_for(SEEDED_MARKER_KEY).read_text(encoding="utf-8"))["replaced"] is True


@pytest.mark.anyio
async def test_a_seed_stopped_part_way_leaves_a_bucket_no_report_restores_from(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    bucket.refuse = landscape_state_key(CASELIST, "scan-acceptances.jsonl")

    with pytest.raises(OSError, match="cut off"):
        await state_over(mac, bucket).seed([CASELIST], replace=False)

    with pytest.raises(LandscapeStateNotSeeded):
        await state_over(tmp_path / "volume", bucket).restore(CASELIST)


# ------------------------------------------------------------------------------------------------
# The restore
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_restore_from_a_bucket_never_seeded_is_refused_and_writes_nothing(
    bucket: CountingBucket, tmp_path: Path
) -> None:
    volume = tmp_path / "volume"

    with pytest.raises(LandscapeStateNotSeeded) as refused:
        await state_over(volume, bucket).restore(CASELIST)

    assert "landscape state seed" in str(refused.value)
    assert not volume.exists()


@pytest.mark.anyio
async def test_a_restore_puts_the_buckets_cache_and_acceptances_on_a_fresh_volume(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    volume = tmp_path / "volume"

    restored = await state_over(volume, bucket).restore(CASELIST)

    assert restored.cache.entries == 3
    assert dict(restored.cache.by_version) == {(TOPIC, "1.0.0"): 3}
    assert (
        classification_cache_path(volume, CASELIST).read_bytes()
        == classification_cache_path(mac, CASELIST).read_bytes()
    )
    assert acceptances_path(volume).read_bytes() == acceptances_path(mac).read_bytes()
    assert not review_directory(volume, CASELIST).exists(), "the queue and the listing are each run's own"


@pytest.mark.anyio
async def test_a_restore_replaces_a_stale_local_cache_with_the_buckets(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    other = tmp_path / "other-mac"
    write_cache(other, "stale")

    restored = await state_over(other, bucket).restore(CASELIST)

    assert restored.cache.entries == 3
    assert "stale" not in classification_cache_path(other, CASELIST).read_text(encoding="utf-8")


@pytest.mark.anyio
async def test_a_piece_the_bucket_lacks_leaves_the_local_file_as_it_is(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    volume = tmp_path / "volume"
    write_cache(volume, "one", "two")

    restored = await state_over(volume, bucket).restore("hsld26")

    assert restored.cache.entries == 0
    assert classification_cache_path(volume, CASELIST).is_file(), "another caselist's file is untouched"


# ------------------------------------------------------------------------------------------------
# The save and its guard
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_save_uploads_what_changed_and_nothing_left_as_restored(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    volume = tmp_path / "volume"
    state = state_over(volume, bucket)
    restored = await state.restore(CASELIST)
    write_cache(volume, "alpha", "beta", "gamma", "delta")

    saved = await state.save(CASELIST, restored)

    assert bucket.puts == [landscape_state_key(CASELIST, "classifications.jsonl")]
    assert (saved.cache_entries_restored, saved.cache_entries_saved, saved.cache_entries_replaced) == (
        3,
        4,
        0,
    )
    assert saved.taxonomy_moves == ()


@pytest.mark.anyio
async def test_a_save_uploads_the_runs_review_queue_and_placements_listing(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    volume = tmp_path / "volume"
    state = state_over(volume, bucket)
    restored = await state.restore(CASELIST)
    review = review_directory(volume, CASELIST)
    review.mkdir(parents=True)
    (review / f"{TOPIC}-review-queue.csv").write_text(
        "normalized_heading,decision\nsolvency,\n", encoding="utf-8"
    )
    (review / f"{TOPIC}-placements.csv").write_text(
        "normalized_heading,decision\nstates cp,\n", encoding="utf-8"
    )

    saved = await state.save(CASELIST, restored)

    assert sorted(bucket.puts) == [
        landscape_state_key(CASELIST, f"review/{TOPIC}-placements.csv"),
        landscape_state_key(CASELIST, f"review/{TOPIC}-review-queue.csv"),
    ]
    assert saved.files_saved == 2


@pytest.mark.anyio
async def test_a_save_that_would_lose_cache_entries_is_refused_and_writes_nothing(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    volume = tmp_path / "volume"
    state = state_over(volume, bucket)
    restored = await state.restore(CASELIST)
    write_cache(volume, "alpha", "beta")

    with pytest.raises(LandscapeCacheWouldShrink) as refused:
        await state.save(CASELIST, restored)

    assert (refused.value.restored, refused.value.saving, refused.value.replaced) == (3, 2, 0)
    assert "nothing of its landscape state was saved" in str(refused.value)
    assert bucket.puts == []


@pytest.mark.anyio
async def test_a_taxonomy_move_may_replace_entries_and_says_how_many(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    volume = tmp_path / "volume"
    state = state_over(volume, bucket)
    restored = await state.restore(CASELIST)
    write_cache(volume, "alpha", "beta", version="1.1.0")

    saved = await state.save(CASELIST, restored)

    assert (saved.cache_entries_restored, saved.cache_entries_saved, saved.cache_entries_replaced) == (
        3,
        2,
        3,
    )
    assert saved.taxonomy_moves == (f"{TOPIC}: 1.0.0 -> 1.1.0",)
    assert bucket.puts == [landscape_state_key(CASELIST, "classifications.jsonl")]


@pytest.mark.anyio
async def test_a_move_explains_only_the_entries_of_the_version_it_left(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    """Another topic's entries gone beside a move are still a loss, and refused."""
    path = classification_cache_path(mac, CASELIST)
    path.write_text(
        path.read_text(encoding="utf-8") + _line("other", topic="ld-synthetic-topic") + "\n", encoding="utf-8"
    )
    await seeded(mac, bucket)
    volume = tmp_path / "volume"
    state = state_over(volume, bucket)
    restored = await state.restore(CASELIST)
    write_cache(volume, "alpha", "beta", version="1.1.0")

    with pytest.raises(LandscapeCacheWouldShrink) as refused:
        await state.save(CASELIST, restored)

    assert (refused.value.restored, refused.value.saving, refused.value.replaced) == (4, 2, 3)
    assert bucket.puts == []


# ------------------------------------------------------------------------------------------------
# The keys, and the coach's files
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_no_key_names_an_environment(mac: Path, bucket: CountingBucket) -> None:
    """The bucket is the environment's; the keys are the same in dev and prod (the ruling, 1)."""
    await state_over(mac, bucket).seed([CASELIST], replace=False)

    keys = [one.key for one in await bucket.list_objects("")]
    assert keys, "the seed wrote something"
    for key in keys:
        assert key.startswith("reports/sync/landscape/")
        assert not {"dev", "prod"} & set(key.split("/")), key


@pytest.mark.anyio
async def test_a_review_fetch_copies_the_queue_and_listing_and_writes_nothing_to_the_bucket(
    mac: Path, bucket: CountingBucket, tmp_path: Path
) -> None:
    await seeded(mac, bucket)
    before = [(one.key, one.size) for one in await bucket.list_objects("")]
    into = tmp_path / "coach"

    fetched = await state_over(tmp_path / "volume", bucket).fetch_review(CASELIST, into)

    assert sorted(path.name for path in fetched) == [f"{TOPIC}-placements.csv", f"{TOPIC}-review-queue.csv"]
    assert (into / f"{TOPIC}-placements.csv").read_text(encoding="utf-8").endswith("spending da,\n")
    assert bucket.puts == []
    assert [(one.key, one.size) for one in await bucket.list_objects("")] == before


@pytest.mark.anyio
async def test_a_review_fetch_of_a_caselist_with_none_saved_copies_nothing(
    bucket: CountingBucket, tmp_path: Path
) -> None:
    assert await state_over(tmp_path / "volume", bucket).fetch_review("hsld26", tmp_path / "coach") == ()
