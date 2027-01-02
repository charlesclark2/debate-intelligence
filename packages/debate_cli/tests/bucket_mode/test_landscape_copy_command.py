"""`landscape copy save` in dev and `landscape copy upload` in prod, as the operator runs them (`v1-e32-t72`).

Two moto buckets, and `synthetic26`'s report published to dev's by `landscape report --publish`. While
one environment's command runs, the AWS configuration names that environment's profile alone, so neither
step could use the other's credentials without failing here. The stops themselves are
`packages/debate_core/tests/application/test_landscape_copy.py`'s. Every name is invented.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

import pytest

from debate_cli.exit_codes import ExitCode
from debate_core.application import landscape_copy
from debate_core.application.caselist.run_lock import BucketWriteGuard, RunTerminated
from debate_core.application.landscape_page_sizes import measure_landscape_pages
from debate_core.application.landscape_run import BUNDLE_FILES
from debate_core.domain.landscape_pages import LandscapePageSizes
from debate_core.integrations import cancelled_downloads
from debate_core.integrations.s3 import S3EvidenceObjectStore
from debate_core.testing.landscape_run import SOURCES, SYNTHETIC_RUN_TOPIC, plant_synthetic_run

from .conftest import BUCKET, PROFILE, World
from .test_bucket_mode_lock import another_runner_holds_the_lock

PROD_BUCKET: Final = "debate-prod-evidence-moto"
PROD_PROFILE: Final = "debate-prod-evidence"
WEEK: Final = ("--caselist", "synthetic26", "--snapshot", "2026-09-15")
PREFIX: Final = "reports/landscape/synthetic26/2026-09-15/"
HIT_WORDS: Final = "Thistle Open"
NAMES: Final = tuple(sorted({part for source in SOURCES for part in source.path.split("/")[:2]})) + (
    "Quillmere",
    "Brindle",
    "Harrowgate",
    "Lantern",
    "Thistle",
    ".docx",
)
"""Every school and team code of the caselist, a word of each school and tournament, and a path's ending."""


class TwoBuckets:
    """Dev and prod, each with its bucket, its data directory and its own AWS profile."""

    def __init__(self, world: World, *, tag: str | None = None) -> None:
        self.world = world
        planted = plant_synthetic_run(
            world.root / "synthetic", planted_tags={("neg-two", 0): tag} if tag else None
        )
        taxonomy = planted.config_dir / "taxonomies" / f"{SYNTHETIC_RUN_TOPIC}.yaml"
        taxonomy.write_text(
            taxonomy.read_text(encoding="utf-8").replace("kind: da,", "kind: da, description: It costs,"),
            encoding="utf-8",
        )
        self.config = ("--config-dir", str(planted.config_dir))
        self.data_dirs = {"dev": planted.data_dir, "prod": planted.data_dir.parent / "prod"}
        self.data_dirs["prod"].mkdir()
        self.beside = sorted(path.name for path in planted.data_dir.parent.iterdir())
        dev_profile = (world.root / "profiles" / "dev.toml").read_text(encoding="utf-8")
        (world.root / "profiles" / "prod.toml").write_text(
            dev_profile.replace(BUCKET, PROD_BUCKET).replace(f'"{PROFILE}"', f'"{PROD_PROFILE}"'),
            encoding="utf-8",
        )
        world.monkeypatch.delenv("DEBATE_CASELIST__API_BASE_URL")  # prod refuses the world's own site
        world.clock.now = datetime(2026, 9, 17, 15, 0, tzinfo=UTC)
        self.environment("dev")
        published = world.run("landscape", "report", "--caselist", "synthetic26", "--publish", *self.config)
        self.published = published["exit_code"] == ExitCode.OK
        world.client.create_bucket(Bucket=PROD_BUCKET)
        objects = planted.data_dir / "objects"
        parsed = sorted((planted.data_dir / "parsed").rglob("*.jsonl"))
        entries = [
            path.read_text(encoding="utf-8").splitlines()[0] for path in parsed if "sha256" in str(path)
        ]
        version = next((planted.data_dir / "parsed" / "synthetic26").iterdir()).name
        world.client.put_object(
            Bucket=BUCKET,
            Key=f"parsed/synthetic26/{version}/index.jsonl",
            Body="".join(f"{entry}\n" for entry in entries).encode(),
        )
        for path in sorted((objects / "manifests").rglob("*.jsonl")):
            for bucket in (BUCKET, PROD_BUCKET):
                world.client.put_object(
                    Bucket=bucket, Key=path.relative_to(objects).as_posix(), Body=path.read_bytes()
                )

    def environment(self, name: str) -> None:
        """Be a process of `name`: its settings, its data directory and its AWS profile, and no other."""
        profile = {"dev": PROFILE, "prod": PROD_PROFILE}[name]
        self.world.monkeypatch.setenv("DEBATE_ENV", name)
        self.world.use(self.data_dirs[name])
        Path(os.environ["AWS_CONFIG_FILE"]).write_text(
            f"[profile {profile}]\nregion = us-east-1\n", encoding="utf-8"
        )
        Path(os.environ["AWS_SHARED_CREDENTIALS_FILE"]).write_text(
            f"[{profile}]\naws_access_key_id = testing\naws_secret_access_key = testing\n", encoding="utf-8"
        )

    def save(self, *more: str) -> tuple[str, ...]:
        self.environment("dev")
        return ("landscape", "copy", "save", *WEEK, *self.config, *more)

    def upload(self, *more: str) -> tuple[str, ...]:
        self.environment("prod")
        return ("landscape", "copy", "upload", *WEEK, *more)

    def files(self, bucket: str) -> dict[str, bytes]:
        listed = self.world.client.list_objects_v2(Bucket=bucket, Prefix=PREFIX).get("Contents", [])
        keys = [str(one.get("Key")) for one in listed]
        return {
            key.removeprefix(PREFIX): self.world.client.get_object(Bucket=bucket, Key=key)["Body"].read()
            for key in keys
        }

    def left_beside(self) -> list[str]:
        """What a step left beside the data directories."""
        now = sorted(path.name for path in self.data_dirs["dev"].parent.iterdir())
        return [name for name in now if name not in self.beside]


def names_in(said: str, world: World) -> list[str]:
    found = [name for name in NAMES if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", said)]
    return [*found, *([str(world.root)] if str(world.root) in said else [])]


def test_the_two_steps_copy_a_week_to_prod_and_name_nobody(
    world: World, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every page is over a budget of one byte, so each kind of page is named: a school's and a team's too."""

    def over_one_byte(report: str, school_view: str, caselist: str, *, budget: int) -> LandscapePageSizes:
        return measure_landscape_pages(report, school_view, caselist, budget=1)

    monkeypatch.setattr("debate_core.application.landscape_copy.measure_landscape_pages", over_one_byte)
    caplog.set_level("DEBUG")
    copying = TwoBuckets(world)
    assert copying.published
    caplog.clear()
    said: list[str] = []

    for arguments, uploaded in (
        (copying.save, None),
        (lambda: copying.save("--execute"), None),
        (copying.upload, 8),
        (lambda: copying.upload("--execute", "--confirm-prod"), 8),
        (lambda: copying.save("--execute"), None),
        (lambda: copying.upload("--execute", "--confirm-prod"), 0),
    ):
        person = world.invoke(*arguments()) if uploaded is None or "--execute" not in arguments() else None
        if person is not None:
            assert person.exit_code == ExitCode.OK, person.output
            said.append(person.output)
        ran = world.run(*arguments())
        assert ran["exit_code"] == ExitCode.OK, ran
        said.append(json.dumps(ran))
        if uploaded is not None:
            assert ran["data"]["upload"] == uploaded
        assert [one["name"] for one in ran["data"]["files"]] == list(BUNDLE_FILES)
        kinds = {page["kind"] for page in ran["data"]["pages_over_budget"]}
        assert {"school", "team", "position", "report-argument"} <= kinds

    assert copying.files(PROD_BUCKET) == copying.files(BUCKET) != {}
    assert copying.left_beside() == []
    ours = [record.getMessage() for record in caplog.records if record.name.startswith("debate_")]
    assert names_in("\n".join([*said, *ours]), world) == []
    assert not any(name in caplog.text for name in NAMES if len(name) > 2), "nor any library's, at DEBUG"


def test_a_stop_prints_its_reason_and_neither_a_hit_nor_a_name(world: World) -> None:
    copying = TwoBuckets(world, tag=f"At {HIT_WORDS}, new spending triggers a crowd-out")
    assert not copying.published, "the publish's own scan stops on it"
    report = copying.data_dirs["dev"] / PREFIX
    for name in BUNDLE_FILES:
        S3EvidenceObjectStore(bucket=BUCKET, client=world.client)._put_file(  # pyright: ignore[reportPrivateUsage]
            f"{PREFIX}{name}", report / name
        )

    stopped = world.run(*copying.save("--execute"))
    person = world.invoke(*copying.save("--execute"))

    assert stopped["exit_code"] == person.exit_code == ExitCode.DOMAIN_FAILURE
    assert stopped["error"]["code"] == "LANDSCAPE_COPY_SCAN_HITS_OPEN"
    assert stopped["error"]["message"].startswith("1 scan hit")
    assert "step 4" in stopped["error"]["hint"]
    assert names_in(json.dumps(stopped) + person.output, world) == []
    assert copying.left_beside() == [] and copying.files(PROD_BUCKET) == {}


def test_devs_run_lock_held_stops_the_first_step(world: World) -> None:
    copying = TwoBuckets(world)
    arguments = copying.save("--execute")
    world.mode("bucket")
    another_runner_holds_the_lock(world, lease_left=timedelta(minutes=10))

    stopped = world.run(*arguments)

    assert stopped["error"]["code"] == "RUN_LOCK_HELD", stopped
    assert copying.left_beside() == []


@pytest.mark.parametrize("step", ["save", "upload"])
def test_each_step_runs_in_its_own_environment_alone(world: World, step: str) -> None:
    copying = TwoBuckets(world)
    arguments = copying.save("--execute") if step == "save" else copying.upload("--execute", "--confirm-prod")
    copying.environment("prod" if step == "save" else "dev")

    refused = world.run(*arguments)

    assert refused["error"]["code"] == "LANDSCAPE_COPY_WRONG_ENVIRONMENT", refused
    assert copying.files(PROD_BUCKET) == {}


@pytest.mark.parametrize(
    ("step", "sent"),
    [("save", signal.SIGINT), ("save", signal.SIGHUP), ("upload", signal.SIGTERM)],
    ids=["save, control-C", "save, the window closed", "upload, told to stop"],
)
def test_an_interrupted_step_leaves_no_local_copy(
    world: World, monkeypatch: pytest.MonkeyPatch, step: str, sent: signal.Signals
) -> None:
    """The signal lands while a thread is still downloading, which then writes its file all the same."""
    copying = TwoBuckets(world)
    assert world.run(*copying.save("--execute"))["exit_code"] == ExitCode.OK
    download = S3EvidenceObjectStore._get_file  # pyright: ignore[reportPrivateUsage]
    finished: list[str] = []

    def interrupted(store: S3EvidenceObjectStore, key: str, destination: Path) -> Any:
        if key == f"{PREFIX}schools.md":
            os.kill(os.getpid(), sent)
            time.sleep(0.3)
            finished.append(key)
        return download(store, key, destination)

    monkeypatch.setattr(S3EvidenceObjectStore, "_get_file", interrupted)
    before = signal.getsignal(sent)

    ran = world.invoke(
        *(copying.save("--execute") if step == "save" else copying.upload("--execute", "--confirm-prod"))
    )

    assert ran.exit_code != ExitCode.OK
    assert finished, "the step reached the download the signal interrupts"
    assert copying.left_beside() == []
    assert "report.md" not in copying.files(PROD_BUCKET)
    assert signal.getsignal(sent) == before


@pytest.mark.parametrize(
    ("step", "sent", "again"),
    [
        ("save", signal.SIGTERM, None),
        ("upload", signal.SIGHUP, None),
        ("save", signal.SIGINT, signal.SIGINT),
    ],
    ids=["save, told to stop", "upload, the window closed", "save, control-C twice"],
)
def test_a_stop_while_a_download_thread_starts_waits_for_that_thread(
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    step: str,
    sent: signal.Signals,
    again: signal.Signals | None,
) -> None:
    """The signal lands inside the thread's start, before the executor has recorded the thread.

    The download then holds its file back until the local copy is deleted, and for 0.3 s at most: a step
    that does not wait for it deletes first, and the file is written again, every time. A second signal
    lands once the step is waiting. asyncio's own five-minute limit on its threads is cut to nothing here.
    """
    copying = TwoBuckets(world)
    assert world.run(*copying.save("--execute"))["exit_code"] == ExitCode.OK
    get_file, download = S3EvidenceObjectStore.get_file, S3EvidenceObjectStore._get_file  # pyright: ignore[reportPrivateUsage]
    start, delete = threading.Thread.start, landscape_copy._delete  # pyright: ignore[reportPrivateUsage]
    wait_for = cancelled_downloads._ended  # pyright: ignore[reportPrivateUsage]
    waited_for, deleted = threading.Event(), threading.Event()
    happened: list[str] = []
    downloading: list[threading.Thread] = []

    async def waiting(thread: Any, on_long_wait: Any) -> None:
        waited_for.set()
        await wait_for(thread, on_long_wait)

    async def on_a_new_thread(store: S3EvidenceObjectStore, key: str, destination: Path) -> Any:
        if key == f"{PREFIX}schools.md":
            asyncio.get_running_loop().set_default_executor(
                ThreadPoolExecutor(thread_name_prefix="schools.md")
            )
        return await get_file(store, key, destination)

    def interrupted(thread: threading.Thread) -> None:
        start(thread)
        if thread.name.startswith("schools.md"):
            downloading.append(thread)
            signal.raise_signal(sent)

    def held_back(store: S3EvidenceObjectStore, key: str, destination: Path) -> Any:
        if key == f"{PREFIX}schools.md":
            if again is not None and waited_for.wait(10):
                signal.pthread_kill(threading.main_thread().ident or 0, again)
            deleted.wait(0.3)
            happened.append("downloaded")
        return download(store, key, destination)

    def recorded(directory: Path) -> None:
        delete(directory)
        if downloading:
            happened.append("deleted")
            deleted.set()

    monkeypatch.setattr(cancelled_downloads, "_ended", waiting)
    monkeypatch.setattr(S3EvidenceObjectStore, "get_file", on_a_new_thread)
    monkeypatch.setattr(S3EvidenceObjectStore, "_get_file", held_back)
    monkeypatch.setattr(threading.Thread, "start", interrupted)
    monkeypatch.setattr(landscape_copy, "_delete", recorded)
    monkeypatch.setattr("asyncio.constants.THREAD_JOIN_TIMEOUT", 0.01)
    before = signal.getsignal(sent)

    ran = world.invoke(
        "--json",
        *(copying.save("--execute") if step == "save" else copying.upload("--execute", "--confirm-prod")),
    )

    ended = [not thread.is_alive() for thread in downloading]
    for thread in downloading:
        thread.join(timeout=10)
    assert copying.left_beside() == []
    assert ended == [True]
    assert happened[:2] == ["downloaded", "deleted"]
    if sent is signal.SIGINT:
        assert (ran.exit_code, ran.output) == (128 + signal.SIGINT, "")
    else:
        assert ran.exit_code == ExitCode.DOMAIN_FAILURE
        assert json.loads(ran.stdout)["error"]["message"] == str(RunTerminated())
    assert "report.md" not in copying.files(PROD_BUCKET)
    assert signal.getsignal(sent) == before


@pytest.mark.parametrize(
    "when",
    ["upload, before its loop starts", "upload, after its loop has ended", "save, after its loop has ended"],
)
def test_a_stop_outside_the_loop_deletes_the_saved_copy(
    world: World, monkeypatch: pytest.MonkeyPatch, when: str
) -> None:
    """Prod's lock is being asked about, or a finished step is deleting the directory it worked in."""
    copying = TwoBuckets(world)
    assert world.run(*copying.save("--execute"))["exit_code"] == ExitCode.OK
    saved = copying.left_beside()
    delete = landscape_copy._delete  # pyright: ignore[reportPrivateUsage]
    saved_then: list[list[str]] = []

    def told(*_: object) -> None:
        saved_then.append([name for name in copying.left_beside() if name in saved])
        signal.raise_signal(signal.SIGTERM)

    def told_while_deleting(directory: Path) -> None:
        if directory.name not in saved:
            told()
        delete(directory)

    save = when.startswith("save")
    arguments = copying.save("--execute") if save else copying.upload("--execute", "--confirm-prod")
    if "before" in when:
        monkeypatch.setattr(BucketWriteGuard, "refuse_a_seeded_bucket", staticmethod(told))
    else:
        monkeypatch.setattr(landscape_copy, "_delete", told_while_deleting)

    ran = world.run(*arguments)

    assert saved_then == [saved], "the saved copy was there when the signal came"
    assert copying.left_beside() == []
    assert (ran["exit_code"], ran["error"]["code"]) == (ExitCode.DOMAIN_FAILURE, "RUN_TERMINATED")
    finished_upload = when == "upload, after its loop has ended"
    assert copying.files(PROD_BUCKET) == (copying.files(BUCKET) if finished_upload else {})
