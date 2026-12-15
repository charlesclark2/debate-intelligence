"""`debate-research store sync | ls | get`, run the way an operator runs them.

Through Typer's `CliRunner` against the real application and the real composition root, so these
exercise the parsing, the guards, the envelope and the exit codes an installed `debate-research`
produces — and, underneath, the real S3 adapter against a moto bucket.

The environments are the point of several of these, so the fixture writes its own profile
directory with a `dev.toml` and a `prod.toml` that name *different* moto buckets and different
SSO profile names, exactly as the committed profiles name different real ones. That is how the
dev/prod split is tested without an AWS account, and it is why no test here reads
`config/profiles/` (those values are checked in
`packages/debate_core/tests/application/test_settings.py`).

Nothing here reaches AWS: moto answers botocore in-process and the workspace's pytest options
disable sockets.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shlex
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import boto3
import pytest
from moto import mock_aws
from tests.fixtures.caselist.build_revised_path_archives import CASELIST as HELD_CASELIST
from tests.fixtures.caselist.build_revised_path_archives import KEPT_PATH, REVISED_PATH
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.exit_codes import ExitCode
from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.errors import LocalStoreAccessDenied
from debate_core.application.evidence_sync import EvidenceSyncService
from debate_core.application.ports.suppression import PathHoldEntry, ReasonCode, disclosure_digest
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.integrations.s3 import SHA256_METADATA_NAME

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

runner = CliRunner()

DEV_BUCKET = "debate-dev-evidence-moto"
PROD_BUCKET = "debate-prod-evidence-moto"
DEV_PROFILE = "debate-dev-evidence"
PROD_PROFILE = "debate-prod-evidence"
MANIFEST_KEY = "manifests/hsld26/2026-09-15.jsonl"
MANIFEST_BODY = b'{"sha256":"5e88489","bytes":48213}\n'
BLOB_PREFIX = "raw/caselist/hsld26"


@pytest.fixture(autouse=True)
def fake_aws_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """An AWS config of this test's own, holding the two evidence profiles and nothing real.

    A real config file rather than `AWS_CONFIG_FILE=/dev/null`, because the profile is not a label
    the CLI carries around: `boto3.session.Session(profile_name=…)` resolves it when the client is
    built and raises `ProfileNotFound` if it is not there. Writing the profiles out is what makes
    these tests exercise the same resolution an operator's laptop does, on credentials that are
    the literal string `testing` and cannot reach an account.

    `AWS_PROFILE` is deleted rather than set: an operator running this suite with a live
    `debate-prod-evidence` session in their own environment must not have it consulted.
    """
    config = tmp_path / "aws-config"
    config.write_text(
        "\n".join(f"[profile {profile}]\nregion = us-east-1\n" for profile in (DEV_PROFILE, PROD_PROFILE)),
        encoding="utf-8",
    )
    credentials = tmp_path / "aws-credentials"
    credentials.write_text(
        "\n".join(
            f"[{profile}]\naws_access_key_id = testing\naws_secret_access_key = testing\n"
            for profile in (DEV_PROFILE, PROD_PROFILE)
        ),
        encoding="utf-8",
    )
    for name, value in {
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "AWS_SECURITY_TOKEN": "testing",
        "AWS_SESSION_TOKEN": "testing",
        "AWS_DEFAULT_REGION": "us-east-1",
        "AWS_EC2_METADATA_DISABLED": "true",
        "AWS_CONFIG_FILE": str(config),
        "AWS_SHARED_CREDENTIALS_FILE": str(credentials),
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    return config


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    """A profile directory this test owns, with dev and prod naming different buckets."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)

    profiles = tmp_path / "profiles"
    profiles.mkdir()
    for environment, bucket, profile in (
        ("dev", DEV_BUCKET, DEV_PROFILE),
        ("prod", PROD_BUCKET, PROD_PROFILE),
    ):
        (profiles / f"{environment}.toml").write_text(
            f'[storage]\ndata_dir = "{tmp_path / environment}"\n'
            f'[storage.s3]\nbucket = "{bucket}"\nregion = "us-east-1"\n'
            f'aws_profile = "{profile}"\n'
            f'[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 1.0\n',
            encoding="utf-8",
        )
    (profiles / "test.toml").write_text(
        f'allow_network = false\n[providers]\nenabled = []\n[storage]\ndata_dir = "{tmp_path / "test"}"\n'
        f'[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 0.0\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(profiles))
    monkeypatch.setenv("DEBATE_ENV", "dev")
    yield profiles


@pytest.fixture
def buckets() -> Iterator[S3Client]:
    """An empty, versioned dev and prod bucket in moto, for the whole of one test."""
    with mock_aws():
        client: S3Client = boto3.client("s3", region_name="us-east-1")  # pyright: ignore[reportUnknownMemberType]
        for bucket in (DEV_BUCKET, PROD_BUCKET):
            client.create_bucket(Bucket=bucket)
            client.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={"Status": "Enabled"})
        yield client


@pytest.fixture
def dev_data_dir(tmp_path: Path) -> Path:
    return tmp_path / "dev"


def write_local_object(data_dir: Path, key: str, body: bytes) -> str:
    path = data_dir / "objects" / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return hashlib.sha256(body).hexdigest()


def write_local_blob(data_dir: Path, body: bytes) -> str:
    digest = hashlib.sha256(body).hexdigest()
    path = data_dir / "blobs" / "sha256" / digest[0:2] / digest[2:4] / digest
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return f"sha256/{digest[0:2]}/{digest[2:4]}/{digest}"


def put_remote_object(client: S3Client, bucket: str, key: str, body: bytes) -> None:
    client.put_object(
        Bucket=bucket,
        Key=key,
        Body=body,
        Metadata={SHA256_METADATA_NAME: hashlib.sha256(body).hexdigest()},
    )


def remote_keys(client: S3Client, bucket: str) -> list[str]:
    listing = client.list_objects_v2(Bucket=bucket)
    return sorted(str(stored.get("Key", "")) for stored in listing.get("Contents", []))


def hold_the_revised_path(data_dir: Path) -> None:
    """A removal's hold on `REVISED_PATH` of the held caselist after 2026-09-08, on this machine's list."""
    asyncio.run(
        RecordedSuppressionList(local_suppression_list_file(data_dir)).append_path_holds(
            [
                PathHoldEntry(
                    caselist=HELD_CASELIST,
                    disclosure=disclosure_digest(HELD_CASELIST, REVISED_PATH),
                    sha256="0" * 64,
                    after_snapshot=date(2026, 9, 8),
                    recorded_at=datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
                    reason=ReasonCode.REQUESTED_BY_TEAM,
                    request_id="RM-2026-01",
                )
            ]
        )
    )


def manifest_of(rows: list[tuple[str, str, int]]) -> bytes:
    """A manifest an older build wrote, one stored `NEW` row per `(path, blob key, size)`."""
    return "".join(
        json.dumps(
            {
                "kind": "member",
                "path": path,
                "classification": "NEW",
                "sha256": key.rsplit("/", 1)[-1],
                "byte_size": size,
            }
        )
        + "\n"
        for path, key, size in rows
    ).encode()


def envelope_of(result: Result) -> dict[str, Any]:
    """Parse the result's stdout, asserting it is exactly one JSON object."""
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"expected one line of JSON on stdout, got {lines!r}"
    parsed = json.loads(lines[0])
    assert isinstance(parsed, dict)
    return parsed


def invoke(*arguments: str) -> Result:
    return runner.invoke(create_app(), list(arguments))


# ------------------------------------------------------------------------------------------------
# store sync: the dry run, and what an apply actually moves (acceptance criterion 1)
# ------------------------------------------------------------------------------------------------


class TestSyncPlansByDefault:
    def test_a_bare_sync_prints_the_counts_and_moves_nothing(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync")

        assert result.exit_code == ExitCode.OK
        assert "new" in result.stdout
        assert "Planned only" in result.stdout
        assert remote_keys(buckets, DEV_BUCKET) == []

    def test_the_dry_run_payload_carries_every_count_and_byte_total(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)
        put_remote_object(buckets, DEV_BUCKET, "reports/hsld26/old.json", b"{}")

        data = envelope_of(invoke("--json", "store", "sync"))["data"]

        assert data["applied"] is False
        assert data["direction"] == "push"
        assert data["bucket"] == DEV_BUCKET
        assert data["counts"] == {
            "new": 1,
            "changed": 0,
            "skipped": 0,
            "would_delete": 1,
            "mismatched": 0,
        }
        assert data["bytes"]["new"] == len(MANIFEST_BODY)
        assert data["transferred"] == 0

    def test_dry_run_is_the_default_and_apply_is_what_transfers(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        assert remote_keys(buckets, DEV_BUCKET) == []
        assert invoke("store", "sync", "--dry-run").exit_code == ExitCode.OK
        assert remote_keys(buckets, DEV_BUCKET) == []

        assert invoke("store", "sync", "--apply").exit_code == ExitCode.OK
        assert remote_keys(buckets, DEV_BUCKET) == [MANIFEST_KEY]

    def test_an_apply_uploads_exactly_what_was_planned_and_a_repeat_does_nothing(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """Acceptance criterion 1, end to end through the command."""
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)
        planned = envelope_of(invoke("--json", "store", "sync"))["data"]

        applied = envelope_of(invoke("--json", "store", "sync", "--apply"))["data"]
        repeated = envelope_of(invoke("--json", "store", "sync"))["data"]

        assert planned["counts"]["new"] == 1
        assert applied["applied"] is True
        assert applied["transferred"] == 1
        assert repeated["counts"]["new"] == 0
        assert repeated["counts"]["changed"] == 0
        assert repeated["counts"]["skipped"] == 1
        assert remote_keys(buckets, DEV_BUCKET) == [MANIFEST_KEY]

    def test_the_prefix_filter_narrows_the_run(self, buckets: S3Client, dev_data_dir: Path) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)
        write_local_object(dev_data_dir, "reports/hsld26/run.json", b"{}")

        invoke("store", "sync", "--prefix", "manifests/", "--apply")

        assert remote_keys(buckets, DEV_BUCKET) == [MANIFEST_KEY]

    def test_blobs_need_the_corpus_prefix_that_says_where_they_belong(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_blob(dev_data_dir, b"a disclosed file")

        refused = invoke("--json", "store", "sync")

        assert refused.exit_code == ExitCode.DOMAIN_FAILURE
        error = envelope_of(refused)["error"]
        assert error["code"] == "UNSYNCABLE_KEYSPACE"
        assert "raw/caselist/hsld26" in error["message"]

    def test_the_corpus_syncs_under_the_prefix_it_is_given(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        key = write_local_blob(dev_data_dir, b"a disclosed file")

        result = invoke("store", "sync", "--blob-prefix", BLOB_PREFIX, "--apply")

        assert result.exit_code == ExitCode.OK
        assert remote_keys(buckets, DEV_BUCKET) == [f"{BLOB_PREFIX}/{key}"]

    def test_a_pull_brings_the_bucket_down(self, buckets: S3Client, dev_data_dir: Path) -> None:
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync", "--pull", "--apply")

        assert result.exit_code == ExitCode.OK
        assert (dev_data_dir / "objects" / MANIFEST_KEY).read_bytes() == MANIFEST_BODY

    def test_the_journal_path_is_reported_so_an_operator_can_find_it(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        data = envelope_of(invoke("--json", "store", "sync", "--apply"))["data"]

        assert data["journal"] == str(dev_data_dir / "sync-journal" / "dev.jsonl")
        assert Path(data["journal"]).is_file()

    def test_a_push_leaves_out_bytes_only_a_row_at_a_held_path_names(
        self, buckets: S3Client, dev_data_dir: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """`v1-e30-t22`, through the composition root. A removal holds a path of the synthetic
        caselist after 2026-09-08, and a manifest an older build wrote for 2026-10-08 has a row
        there; another row names a file at a path nothing holds. `caselist publish` uploads only
        the second, and `store sync` must not push the first behind its back."""
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        held = write_local_blob(dev_data_dir, b"uploaded again after the removal")
        other = write_local_blob(dev_data_dir, b"the other team's file")
        write_local_object(
            dev_data_dir,
            f"manifests/{HELD_CASELIST}/2026-10-08.jsonl",
            manifest_of(
                [
                    (REVISED_PATH, held, len(b"uploaded again after the removal")),
                    (KEPT_PATH, other, len(b"the other team's file")),
                ]
            ),
        )
        hold_the_revised_path(dev_data_dir)
        prefix = f"raw/caselist/{HELD_CASELIST}"

        result = invoke(
            "--json", "store", "sync", "--prefix", f"{prefix}/", "--blob-prefix", prefix, "--apply"
        )

        assert result.exit_code == ExitCode.OK, result.stdout
        data = envelope_of(result)["data"]
        assert (data["counts"]["new"], data["counts"]["skipped"]) == (1, 1)
        assert remote_keys(buckets, DEV_BUCKET) == [f"{prefix}/{other}"]

    def test_a_push_leaves_out_a_manifest_the_publisher_withholds(
        self, buckets: S3Client, dev_data_dir: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """`v1-e30-t25`, through the composition root. The same hold, and the manifest an older build
        wrote for 2026-10-08 with a row at the held path; `caselist publish` withholds it, and so must a
        push. The week after, with only the other team's row, is pushed beside it."""
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        held = write_local_blob(dev_data_dir, b"uploaded again after the removal")
        other = write_local_blob(dev_data_dir, b"the other team's file")
        withheld = f"manifests/{HELD_CASELIST}/2026-10-08.jsonl"
        pushed = f"manifests/{HELD_CASELIST}/2026-10-15.jsonl"
        write_local_object(
            dev_data_dir,
            withheld,
            manifest_of(
                [
                    (REVISED_PATH, held, len(b"uploaded again after the removal")),
                    (KEPT_PATH, other, len(b"the other team's file")),
                ]
            ),
        )
        write_local_object(
            dev_data_dir, pushed, manifest_of([(KEPT_PATH, other, len(b"the other team's file"))])
        )
        hold_the_revised_path(dev_data_dir)

        result = invoke("--json", "store", "sync", "--prefix", f"manifests/{HELD_CASELIST}/", "--apply")

        assert result.exit_code == ExitCode.OK, result.stdout
        data = envelope_of(result)["data"]
        assert (data["counts"]["new"], data["counts"]["skipped"]) == (1, 1)
        assert remote_keys(buckets, DEV_BUCKET) == [pushed]
        assert REVISED_PATH not in result.stdout


# ------------------------------------------------------------------------------------------------
# store sync: why it skipped what it skipped (v1-e29-t11)
# ------------------------------------------------------------------------------------------------

#: Every key of `store sync --json`'s `data` before `v1-e29-t11`, as `v1.1.0-dev.59` writes it.
PAYLOAD_KEYS_BEFORE_SKIP_REASONS = frozenset(
    {
        "environment",
        "bucket",
        "direction",
        "prefix",
        "applied",
        "counts",
        "bytes",
        "remote_head_requests",
        "transferred",
        "bytes_transferred",
        "failed",
        "mismatched",
        "journal",
    }
)
HELD_BODY = b"uploaded again after the removal"
OTHER_BODY = b"the other team's file"
WITHHELD_WEEK = f"manifests/{HELD_CASELIST}/2026-10-08.jsonl"
PUSHED_WEEK = f"manifests/{HELD_CASELIST}/2026-10-15.jsonl"


def a_week_the_publisher_withholds(data_dir: Path) -> str:
    """`v1-e30-t25`'s scene: a removal holds the revised path, and an older build's manifest for
    2026-10-08 has a row there whose bytes no other row names, beside the other team's row. The week
    after has only the other team's row. Returns the held upload's digest."""
    held = write_local_blob(data_dir, HELD_BODY)
    other = write_local_blob(data_dir, OTHER_BODY)
    write_local_object(
        data_dir,
        WITHHELD_WEEK,
        manifest_of([(REVISED_PATH, held, len(HELD_BODY)), (KEPT_PATH, other, len(OTHER_BODY))]),
    )
    write_local_object(data_dir, PUSHED_WEEK, manifest_of([(KEPT_PATH, other, len(OTHER_BODY))]))
    hold_the_revised_path(data_dir)
    return held.rsplit("/", 1)[-1]


def flattened(result: Result) -> str:
    """The output with every run of whitespace one space: a caption wraps at the table's width."""
    return " ".join(result.stdout.split())


def push_everything(*options: str) -> Result:
    return invoke(*options, "store", "sync", "--blob-prefix", f"raw/caselist/{HELD_CASELIST}", "--apply")


class TestSkipReasons:
    @pytest.fixture(autouse=True)
    def temporary_home(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("HOME", str(tmp_path / "home"))

    def test_the_json_breaks_the_skips_down_by_kind_with_the_publishers_message(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """A push that withholds a manifest and leaves out a held-only blob: each kind with its count
        and key prefixes, and the withheld manifest with the publisher's message, word for word."""
        held = a_week_the_publisher_withholds(dev_data_dir)

        result = push_everything("--json")

        assert result.exit_code == ExitCode.OK, result.stdout
        assert envelope_of(result)["data"]["skipped_reasons"] == {
            "held_only_blob": {"count": 1, "key_prefixes": ["raw/caselist"]},
            "withheld_manifest": {
                "count": 1,
                "key_prefixes": ["manifests/te"],
                "messages": [
                    f"the local manifest still has 1 row(s) at a path a removal holds: {held} (RM-2026-01), "
                    "whose bytes no other row names and were not uploaded (1); re-run `caselist remove` "
                    "for them on this machine to rewrite it"
                ],
                "request_ids": ["RM-2026-01"],
            },
        }
        assert not [word for word in ("Alder Point", "Birch Hill", "KR", ".docx") if word in result.stdout]

    def test_the_caption_names_the_withheld_manifest_and_the_removal_to_run_again(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        a_week_the_publisher_withholds(dev_data_dir)

        result = push_everything()

        assert result.exit_code == ExitCode.OK, result.stdout
        assert (
            "WITHHELD MANIFESTS: 1 manifest(s) the publisher withholds, left on this machine (RM-2026-01). "
            "Run the same removal again on this machine (caselist remove … --request RM-2026-01) to "
            "rewrite them, then push again; --json has the publisher's message for each."
        ) in flattened(result)
        assert "held_only_blob" not in result.stdout
        assert not [word for word in ("Alder Point", "Birch Hill", ".docx") if word in result.stdout]

    def test_a_manifest_the_publisher_cannot_read_has_its_own_caption_line(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        unreadable = f"manifests/{HELD_CASELIST}/2026-10-13.jsonl"
        write_local_object(dev_data_dir, unreadable, b"not a manifest row\n")

        table = invoke("store", "sync", "--prefix", "manifests/")
        data = envelope_of(invoke("--json", "store", "sync", "--prefix", "manifests/"))["data"]

        assert (
            "UNREADABLE MANIFESTS: 1 manifest(s) the publisher cannot read, left on this machine; "
            "--json has the key and line number of each."
        ) in flattened(table)
        assert "WITHHELD MANIFESTS" not in flattened(table)
        assert data["skipped_reasons"] == {
            "unreadable_manifest": {
                "count": 1,
                "key_prefixes": ["manifests/te"],
                "messages": [f"{unreadable} line 1 is not a usable manifest row: not JSON"],
                "request_ids": [],
            }
        }

    def test_identical_and_journaled_skips_stay_a_count_with_no_caption_line(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """One manifest pushed by this machine, so journaled, and one report the bucket already held."""
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)
        invoke("store", "sync", "--apply")
        write_local_object(dev_data_dir, "reports/hsld26/run.json", b"{}")
        put_remote_object(buckets, DEV_BUCKET, "reports/hsld26/run.json", b"{}")

        data = envelope_of(invoke("--json", "store", "sync"))["data"]
        table = invoke("store", "sync")

        assert data["skipped_reasons"] == {
            "identical": {"count": 1, "key_prefixes": ["reports/hsld"]},
            "journaled": {"count": 1, "key_prefixes": ["manifests/hs"]},
        }
        assert "MANIFESTS:" not in flattened(table)
        assert "Planned only" in flattened(table)

    def test_a_pull_reports_the_same_way(self, buckets: S3Client, dev_data_dir: Path) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        data = envelope_of(invoke("--json", "store", "sync", "--pull"))["data"]

        assert data["skipped_reasons"] == {"identical": {"count": 1, "key_prefixes": ["manifests/hs"]}}

    def test_every_earlier_key_keeps_its_shape_and_value_beside_the_new_one(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """Acceptance criterion 2. `skipped_reasons` is the one key added; a reader that knows only the
        earlier keys reads each with the value it had: one manifest and one blob sent, one of each
        left out, nothing failed."""
        a_week_the_publisher_withholds(dev_data_dir)

        data = envelope_of(push_everything("--json"))["data"]

        assert set(data) == PAYLOAD_KEYS_BEFORE_SKIP_REASONS | {"skipped_reasons"}
        withheld_size = (dev_data_dir / "objects" / WITHHELD_WEEK).stat().st_size
        pushed_size = (dev_data_dir / "objects" / PUSHED_WEEK).stat().st_size
        assert {key: data[key] for key in PAYLOAD_KEYS_BEFORE_SKIP_REASONS} == {
            "environment": "dev",
            "bucket": DEV_BUCKET,
            "direction": "push",
            "prefix": "",
            "applied": True,
            "counts": {"new": 2, "changed": 0, "skipped": 2, "would_delete": 0, "mismatched": 0},
            "bytes": {
                "new": len(OTHER_BODY) + pushed_size,
                "changed": 0,
                "skipped": len(HELD_BODY) + withheld_size,
                "would_delete": 0,
                "mismatched": 0,
            },
            "remote_head_requests": 0,
            "transferred": 2,
            "bytes_transferred": len(OTHER_BODY) + pushed_size,
            "failed": [],
            "mismatched": [],
            "journal": str(dev_data_dir / "sync-journal" / "dev.jsonl"),
        }

    def test_a_failed_run_carries_the_breakdown_for_the_scheduled_consumer(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        key = write_local_blob(dev_data_dir, b"a disclosed file")
        put_remote_object(buckets, DEV_BUCKET, f"{BLOB_PREFIX}/{key}", b"something else entirely")
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        details = envelope_of(invoke("--json", "store", "sync", "--blob-prefix", BLOB_PREFIX))["error"][
            "details"
        ]

        assert details["skipped_reasons"] == {"identical": {"count": 1, "key_prefixes": ["manifests/hs"]}}


# ------------------------------------------------------------------------------------------------
# store sync never moves parsed/, and names the stale copy an earlier pull left (v1-e29-t12)
# ------------------------------------------------------------------------------------------------

PARSED_TABLE = "parsed/hsld26/2099.01.01-docx-9/occurrences.jsonl"
PARSED_INDEX = "parsed/hsld26/2099.01.01-docx-9/index.jsonl"
PARSED_SOURCE_NAME = f"{'5e88' * 16}.jsonl"
PARSED_SOURCE = f"parsed/hsld26/2099.01.01-docx-9/sha256/5e/88/{PARSED_SOURCE_NAME}"


def parsed_store_line(count: int) -> str:
    return (
        f"PARSED STORE: {count} object(s) under parsed/ left as they are on both sides. store sync never "
        "moves the parsed store: caselist parse --publish is what publishes it."
    )


def stale_copy_line(data_dir: Path, files: int) -> str:
    directory = data_dir / "objects" / "parsed"
    return (
        f"STALE PARSED COPY: {directory} holds {files} file(s) an earlier store sync --pull copied from "
        "the bucket. Nothing reads them, and store sync no longer moves them. Remove them with: "
        f"rm -r {shlex.quote(str(directory))}"
    )


def a_stale_copy(data_dir: Path) -> None:
    """What `store sync --pull` copied into `objects/parsed/` before this task: three files."""
    for key in (PARSED_TABLE, PARSED_INDEX, PARSED_SOURCE):
        write_local_object(data_dir, key, b'{"record": "synthetic"}\n')


class TestTheParsedStoreIsNotSynced:
    def test_a_push_moves_nothing_under_parsed_and_says_who_publishes_it(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        a_stale_copy(dev_data_dir)
        put_remote_object(buckets, DEV_BUCKET, PARSED_TABLE, b'{"record": "the bucket\'s"}\n')
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync", "--apply")

        assert result.exit_code == ExitCode.OK, result.stdout
        assert parsed_store_line(3) in flattened(result)
        assert remote_keys(buckets, DEV_BUCKET) == [MANIFEST_KEY, PARSED_TABLE]
        assert buckets.get_object(Bucket=DEV_BUCKET, Key=PARSED_TABLE)["Body"].read() == (
            b'{"record": "the bucket\'s"}\n'
        )

    def test_a_pull_brings_nothing_under_parsed_down_and_says_the_same(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        for key in (PARSED_TABLE, PARSED_INDEX):
            put_remote_object(buckets, DEV_BUCKET, key, b'{"record": "synthetic"}\n')
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync", "--pull", "--apply")

        assert result.exit_code == ExitCode.OK, result.stdout
        assert parsed_store_line(2) in flattened(result)
        assert (dev_data_dir / "objects" / MANIFEST_KEY).read_bytes() == MANIFEST_BODY
        assert not (dev_data_dir / "objects" / "parsed").exists()

    def test_the_json_counts_parsed_as_its_own_kind_of_skip(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        a_stale_copy(dev_data_dir)
        put_remote_object(buckets, DEV_BUCKET, "parsed/hsld26/2099.01.01-docx-9/failures.jsonl", b"{}\n")

        for direction in ((), ("--pull",)):
            data = envelope_of(invoke("--json", "store", "sync", *direction))["data"]
            assert data["skipped_reasons"] == {"parsed_store": {"count": 4, "key_prefixes": ["parsed/hsld2"]}}
            assert data["counts"]["would_delete"] == 0

    @pytest.mark.parametrize("direction", [(), ("--pull",)])
    def test_a_dry_run_reports_a_stale_copy_with_the_command_that_removes_it(
        self, buckets: S3Client, dev_data_dir: Path, direction: tuple[str, ...]
    ) -> None:
        a_stale_copy(dev_data_dir)

        result = invoke("store", "sync", *direction)

        assert result.exit_code == ExitCode.OK, result.stdout
        assert stale_copy_line(dev_data_dir, 3) in result.stderr.splitlines()
        assert (dev_data_dir / "objects" / PARSED_SOURCE).is_file()
        assert PARSED_SOURCE_NAME not in result.stdout + result.stderr
        assert "occurrences.jsonl" not in result.stdout + result.stderr

    def test_the_stale_copy_is_reported_on_the_console_and_nowhere_else(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """Not in the `--json` payload and not in the journal, and never deleted by an apply either."""
        a_stale_copy(dev_data_dir)
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        payload = invoke("--json", "store", "sync").stdout
        applied = invoke("store", "sync", "--apply")

        assert "objects/parsed" not in payload
        assert "STALE PARSED COPY" not in applied.stdout + applied.stderr
        journal = (dev_data_dir / "sync-journal" / "dev.jsonl").read_text(encoding="utf-8")
        assert [json.loads(line)["key"] for line in journal.splitlines()] == [MANIFEST_KEY]
        assert (dev_data_dir / "objects" / PARSED_SOURCE).is_file()

    def test_the_command_quotes_a_data_directory_a_shell_would_split(
        self, buckets: S3Client, isolated_environment: Path, tmp_path: Path
    ) -> None:
        """A space and an apostrophe in the path: the printed `rm -r` names the one directory."""
        data_dir = tmp_path / "Charlie's evidence" / "dev"
        dev_profile = isolated_environment / "dev.toml"
        dev_profile.write_text(
            dev_profile.read_text(encoding="utf-8").replace(
                f'data_dir = "{tmp_path / "dev"}"', f'data_dir = "{data_dir}"'
            ),
            encoding="utf-8",
        )
        a_stale_copy(data_dir)

        result = invoke("store", "sync")

        assert result.exit_code == ExitCode.OK, result.stdout
        [line] = [line for line in result.stderr.splitlines() if line.startswith("STALE PARSED COPY")]
        assert line == stale_copy_line(data_dir, 3)
        assert line.endswith(f"rm -r '{tmp_path}/Charlie'\"'\"'s evidence/dev/objects/parsed'")

    def test_a_machine_with_no_stale_copy_hears_nothing_about_one(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync")

        assert result.exit_code == ExitCode.OK, result.stdout
        assert "STALE PARSED COPY" not in result.stdout + result.stderr
        assert "PARSED STORE" not in flattened(result)


# ------------------------------------------------------------------------------------------------
# The stale-copy note comes before the plan, so a refused plan cannot hide it (v1-e29-t13)
# ------------------------------------------------------------------------------------------------

UNMAPPED_BLOB_REFUSAL = (
    "the blobs keyspace holds 1 object(s) and no remote prefix was given for them; a "
    "content-addressed key needs the prefix that says which corpus it belongs to, such as "
    "raw/caselist/hsld26 or raw/openev/2026 (docs/architecture/evidence-store-layout.md)"
)
CHECK_FAILED_LINE = (
    "STALE PARSED COPY: could not look for one ({code}); the plan below does not depend on it."
)


def stale_copy_lines(result: Result) -> list[str]:
    return [line for line in result.stderr.splitlines() if line.startswith("STALE PARSED COPY")]


def assert_the_unmapped_blob_refusal(result: Result) -> None:
    """The refusal `store sync` gave before v1-e29-t13: the same code, message and exit."""
    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.stdout
    error = envelope_of(result)["error"]
    assert error["code"] == "UNSYNCABLE_KEYSPACE"
    assert error["message"] == UNMAPPED_BLOB_REFUSAL


# ------------------------------------------------------------------------------------------------
# store sync never moves reports/sync/, the weekly run's lock and state (v1-e40-t27)
# ------------------------------------------------------------------------------------------------

RUN_LOCK = "reports/sync/run-lock.json"
RUN_LOG = "reports/sync/state/caselist-sync-runs.jsonl"
DOWNLOAD_LEDGER = "reports/sync/state/caselist-sync-download-starts.json"


def run_lock_and_state_line(count: int) -> str:
    return (
        f"RUN LOCK AND STATE: {count} object(s) under reports/sync/ left as they are on both sides. store "
        "sync never moves the weekly run's lock or its state: the run and its seed write them."
    )


def the_copies_an_earlier_pull_left(data_dir: Path) -> None:
    for key in (RUN_LOCK, RUN_LOG, DOWNLOAD_LEDGER):
        write_local_object(data_dir, key, b'{"an earlier pull": "copied this"}\n')


class TestTheRunLockAndStateAreNotSynced:
    """In local mode, which this module's installation is: the bucket holds no lock, so a push applies."""

    @pytest.mark.parametrize("direction", [(), ("--pull",)])
    def test_a_dry_run_says_what_it_left_out_by_count_on_a_line_of_its_own(
        self, buckets: S3Client, dev_data_dir: Path, direction: tuple[str, ...]
    ) -> None:
        the_copies_an_earlier_pull_left(dev_data_dir)
        put_remote_object(buckets, DEV_BUCKET, RUN_LOCK, b'{"state": "free", "the bucket\'s": true}\n')
        put_remote_object(
            buckets, DEV_BUCKET, "reports/sync/state/caselist-sync-openev-deliveries.json", b"{}\n"
        )

        result = invoke("store", "sync", *direction)

        assert result.exit_code == ExitCode.OK, result.stdout
        assert run_lock_and_state_line(4) in flattened(result)
        for name in ("run-lock.json", "caselist-sync-runs", "download-starts", "openev-deliveries"):
            assert name not in result.stdout + result.stderr

    def test_the_json_counts_reports_sync_as_its_own_kind_of_skip(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        the_copies_an_earlier_pull_left(dev_data_dir)
        put_remote_object(buckets, DEV_BUCKET, "reports/sync/landscape/seeded.json", b"{}\n")

        for direction in ((), ("--pull",)):
            data = envelope_of(invoke("--json", "store", "sync", *direction))["data"]
            assert data["skipped_reasons"] == {
                "run_lock_and_state": {"count": 4, "key_prefixes": ["reports/sync"]}
            }
            assert data["counts"]["would_delete"] == 0

    def test_a_push_of_the_copies_an_earlier_pull_left_sends_none_of_them(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """A bucket with no lock: in local mode the push applies, and it would have put a lock there."""
        the_copies_an_earlier_pull_left(dev_data_dir)
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync", "--apply")

        assert result.exit_code == ExitCode.OK, result.stdout
        assert run_lock_and_state_line(3) in flattened(result)
        assert remote_keys(buckets, DEV_BUCKET) == [MANIFEST_KEY]

    def test_a_pull_brings_none_of_it_down(self, buckets: S3Client, dev_data_dir: Path) -> None:
        for key in (RUN_LOCK, RUN_LOG, DOWNLOAD_LEDGER):
            put_remote_object(buckets, DEV_BUCKET, key, b'{"the bucket\'s": true}\n')
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync", "--pull", "--apply")

        assert result.exit_code == ExitCode.OK, result.stdout
        assert (dev_data_dir / "objects" / MANIFEST_KEY).read_bytes() == MANIFEST_BODY
        assert not (dev_data_dir / "objects" / "reports" / "sync").exists()

    def test_a_run_with_nothing_under_reports_sync_has_no_such_line(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "sync")

        assert "RUN LOCK AND STATE" not in result.stdout + result.stderr


class TestTheStaleCopyNoteComesBeforeThePlan:
    def test_a_dry_run_refused_for_want_of_a_blob_prefix_still_reports_the_stale_copy(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """The run of 2026-10-22: blobs on this machine, no --blob-prefix, and an old parsed copy."""
        a_stale_copy(dev_data_dir)
        write_local_blob(dev_data_dir, b"a disclosed file")

        result = invoke("store", "sync")

        assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.stdout
        stderr = result.stderr.splitlines()
        assert stale_copy_lines(result) == [stale_copy_line(dev_data_dir, 3)]
        refusal = next(index for index, line in enumerate(stderr) if "UNSYNCABLE_KEYSPACE" in line)
        assert stderr.index(stale_copy_line(dev_data_dir, 3)) < refusal
        assert "STALE PARSED COPY" not in result.stdout
        assert (dev_data_dir / "objects" / PARSED_SOURCE).is_file()
        assert PARSED_SOURCE_NAME not in result.stdout + result.stderr

    def test_the_refusal_is_the_same_with_the_note_in_front_of_it(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        a_stale_copy(dev_data_dir)
        write_local_blob(dev_data_dir, b"a disclosed file")

        refused = invoke("--json", "store", "sync")

        assert_the_unmapped_blob_refusal(refused)
        assert stale_copy_lines(refused) == [stale_copy_line(dev_data_dir, 3)]
        assert "STALE PARSED COPY" not in refused.stdout
        assert "objects/parsed" not in refused.stdout

    def test_a_refused_dry_run_with_no_stale_copy_hears_nothing_about_one(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        write_local_blob(dev_data_dir, b"a disclosed file")

        refused = invoke("--json", "store", "sync")
        console = invoke("store", "sync")

        assert_the_unmapped_blob_refusal(refused)
        assert console.exit_code == ExitCode.DOMAIN_FAILURE
        for result in (refused, console):
            assert "STALE PARSED COPY" not in result.stdout + result.stderr

    @pytest.mark.parametrize("output", [(), ("--json",)])
    def test_a_dry_run_that_plans_prints_the_note_once(
        self, buckets: S3Client, dev_data_dir: Path, output: tuple[str, ...]
    ) -> None:
        a_stale_copy(dev_data_dir)
        write_local_blob(dev_data_dir, b"a disclosed file")

        result = invoke(*output, "store", "sync", "--blob-prefix", BLOB_PREFIX)

        assert result.exit_code == ExitCode.OK, result.stdout
        assert stale_copy_lines(result) == [stale_copy_line(dev_data_dir, 3)]
        assert "STALE PARSED COPY" not in result.stdout
        assert "objects/parsed" not in result.stdout

    def test_an_apply_refused_for_want_of_a_blob_prefix_is_unchanged(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        a_stale_copy(dev_data_dir)
        write_local_blob(dev_data_dir, b"a disclosed file")

        refused = invoke("--json", "store", "sync", "--apply")

        assert_the_unmapped_blob_refusal(refused)
        assert "STALE PARSED COPY" not in refused.stdout + refused.stderr
        assert remote_keys(buckets, DEV_BUCKET) == []
        assert (dev_data_dir / "objects" / PARSED_SOURCE).is_file()

    @pytest.mark.parametrize(
        ("failure", "code"),
        [
            (LocalStoreAccessDenied("list", "the named-object directory"), "STORE_ACCESS_DENIED"),
            (
                PermissionError(13, "Permission denied", "/Users/someone/dev/objects/parsed"),
                "PermissionError",
            ),
        ],
    )
    def test_a_check_that_fails_neither_hides_nor_replaces_the_refusal(
        self,
        buckets: S3Client,
        dev_data_dir: Path,
        monkeypatch: pytest.MonkeyPatch,
        failure: Exception,
        code: str,
    ) -> None:
        """The note is advice: when the check cannot be made, the plan's own outcome is the run's."""

        async def the_check_fails(self: EvidenceSyncService) -> None:
            raise failure

        monkeypatch.setattr(EvidenceSyncService, "stale_parsed_copy", the_check_fails)
        write_local_blob(dev_data_dir, b"a disclosed file")

        refused = invoke("--json", "store", "sync")
        planned = invoke("--json", "store", "sync", "--blob-prefix", BLOB_PREFIX)

        assert_the_unmapped_blob_refusal(refused)
        assert planned.exit_code == ExitCode.OK, planned.stdout
        for result in (refused, planned):
            assert stale_copy_lines(result) == [CHECK_FAILED_LINE.format(code=code)]
            assert "/Users/someone" not in result.stdout + result.stderr
            assert "STALE PARSED COPY" not in result.stdout


# ------------------------------------------------------------------------------------------------
# The environments and the production guard (acceptance criterion 4)
# ------------------------------------------------------------------------------------------------


class TestEnvironments:
    def test_dev_and_prod_resolve_to_different_buckets_and_profiles(
        self, buckets: S3Client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        development = envelope_of(invoke("--json", "config", "show"))["data"]
        monkeypatch.setenv("DEBATE_ENV", "prod")
        production = envelope_of(invoke("--json", "config", "show"))["data"]

        assert development["settings"]["storage.s3.bucket"] == DEV_BUCKET
        assert production["settings"]["storage.s3.bucket"] == PROD_BUCKET
        assert development["settings"]["storage.s3.aws_profile"] == DEV_PROFILE
        assert production["settings"]["storage.s3.aws_profile"] == PROD_PROFILE

    def test_a_sync_writes_to_the_bucket_its_environment_names(
        self, buckets: S3Client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        write_local_object(tmp_path / "dev", MANIFEST_KEY, MANIFEST_BODY)
        write_local_object(tmp_path / "prod", "manifests/hsld26/prod.jsonl", b"{}")

        invoke("store", "sync", "--apply")
        monkeypatch.setenv("DEBATE_ENV", "prod")
        invoke("store", "sync", "--apply", "--confirm-prod")

        assert remote_keys(buckets, DEV_BUCKET) == [MANIFEST_KEY]
        assert remote_keys(buckets, PROD_BUCKET) == ["manifests/hsld26/prod.jsonl"]

    def test_pushing_to_prod_without_confirm_prod_is_refused(
        self, buckets: S3Client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        write_local_object(tmp_path / "prod", MANIFEST_KEY, MANIFEST_BODY)
        monkeypatch.setenv("DEBATE_ENV", "prod")

        refused = invoke("--json", "store", "sync", "--apply")

        assert refused.exit_code == ExitCode.DOMAIN_FAILURE
        error = envelope_of(refused)["error"]
        assert error["code"] == "CONFIRMATION_REQUIRED"
        assert "--confirm-prod" in error["message"]
        assert remote_keys(buckets, PROD_BUCKET) == []

    def test_a_prod_dry_run_needs_no_confirmation(
        self, buckets: S3Client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Reading what would change is how an operator decides whether to confirm."""
        write_local_object(tmp_path / "prod", MANIFEST_KEY, MANIFEST_BODY)
        monkeypatch.setenv("DEBATE_ENV", "prod")

        result = invoke("--json", "store", "sync")

        assert result.exit_code == ExitCode.OK
        assert envelope_of(result)["data"]["counts"]["new"] == 1
        assert remote_keys(buckets, PROD_BUCKET) == []

    def test_a_prod_pull_needs_no_confirmation(
        self, buckets: S3Client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        put_remote_object(buckets, PROD_BUCKET, MANIFEST_KEY, MANIFEST_BODY)
        monkeypatch.setenv("DEBATE_ENV", "prod")

        result = invoke("store", "sync", "--pull", "--apply")

        assert result.exit_code == ExitCode.OK
        assert (tmp_path / "prod" / "objects" / MANIFEST_KEY).read_bytes() == MANIFEST_BODY

    def test_the_test_environment_names_no_bucket_and_is_refused(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("DEBATE_ENV", "test")

        refused = invoke("--json", "store", "sync")

        assert refused.exit_code == ExitCode.DOMAIN_FAILURE
        error = envelope_of(refused)["error"]
        assert error["code"] == "EVIDENCE_STORE_NOT_CONFIGURED"
        assert "names no evidence bucket" in error["message"]

    def test_applying_under_the_test_environment_is_refused_before_anything_is_listed(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("DEBATE_ENV", "test")

        refused = invoke("--json", "store", "sync", "--apply")

        assert envelope_of(refused)["error"]["code"] == "ENVIRONMENT_NOT_SYNCABLE"

    def test_an_environment_that_is_not_one_of_the_three_fails_fast(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("DEBATE_ENV", "staging")

        refused = invoke("--json", "store", "sync")

        assert refused.exit_code == ExitCode.DOMAIN_FAILURE
        assert envelope_of(refused)["error"]["code"] == "CONFIGURATION_ERROR"


# ------------------------------------------------------------------------------------------------
# Failures the operator has to act on (acceptance criteria 2 and 4)
# ------------------------------------------------------------------------------------------------


class TestFailures:
    def test_a_blob_that_differs_from_the_bucket_fails_the_command(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """Acceptance criterion 2: a mismatch exits non-zero, and nothing is overwritten."""
        key = write_local_blob(dev_data_dir, b"a disclosed file")
        put_remote_object(buckets, DEV_BUCKET, f"{BLOB_PREFIX}/{key}", b"something else entirely")

        result = invoke("--json", "store", "sync", "--blob-prefix", BLOB_PREFIX, "--apply")

        assert result.exit_code == ExitCode.DOMAIN_FAILURE
        error = envelope_of(result)["error"]
        assert error["code"] == "BLOB_INTEGRITY_ERROR"
        assert error["details"]["counts"]["mismatched"] == 1
        assert error["details"]["first_key"] == f"{BLOB_PREFIX}/{key}"
        stored = buckets.get_object(Bucket=DEV_BUCKET, Key=f"{BLOB_PREFIX}/{key}")
        assert stored["Body"].read() == b"something else entirely"

    def test_a_failed_run_still_reports_every_count_for_the_scheduled_consumer(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        key = write_local_blob(dev_data_dir, b"a disclosed file")
        put_remote_object(buckets, DEV_BUCKET, f"{BLOB_PREFIX}/{key}", b"something else entirely")
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("--json", "store", "sync", "--blob-prefix", BLOB_PREFIX, "--apply")

        envelope = envelope_of(result)
        assert envelope["status"] == "error"
        assert envelope["error"]["exit_code"] == result.exit_code
        assert envelope["error"]["details"]["transferred"] == 1
        assert envelope["error"]["details"]["journal"] is not None

    def test_a_person_still_sees_the_table_when_the_run_failed(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        key = write_local_blob(dev_data_dir, b"a disclosed file")
        put_remote_object(buckets, DEV_BUCKET, f"{BLOB_PREFIX}/{key}", b"something else entirely")

        result = invoke("store", "sync", "--blob-prefix", BLOB_PREFIX, "--apply")

        assert result.exit_code == ExitCode.DOMAIN_FAILURE
        assert "mismatched" in result.stdout
        assert "BLOB_INTEGRITY_ERROR" in result.stderr

    def test_an_expired_sso_session_is_one_line_and_not_a_traceback(
        self, dev_data_dir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Acceptance criterion 4. There is no moto here: nothing answers, as nothing would."""
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        def no_session(*_: object, **__: object) -> None:
            from botocore.exceptions import UnauthorizedSSOTokenError

            raise UnauthorizedSSOTokenError

        monkeypatch.setattr("botocore.client.BaseClient._make_api_call", no_session)

        result = invoke("store", "sync")

        # 3, not 1: logging in again and re-running succeeds (v1-e01-t20).
        assert result.exit_code == ExitCode.RETRIEVAL_FAILURE
        assert "aws sso login --profile debate-dev-evidence" in result.stderr
        assert "Traceback" not in result.stderr
        assert "STORE_CREDENTIALS_EXPIRED" in result.stderr

    def test_an_expired_sso_session_reports_the_hint_as_a_field_for_a_program(
        self, dev_data_dir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def no_session(*_: object, **__: object) -> None:
            from botocore.exceptions import UnauthorizedSSOTokenError

            raise UnauthorizedSSOTokenError

        monkeypatch.setattr("botocore.client.BaseClient._make_api_call", no_session)

        error = envelope_of(invoke("--json", "store", "sync"))["error"]

        assert error["code"] == "STORE_CREDENTIALS_EXPIRED"
        assert error["hint"] == "aws sso login --profile debate-dev-evidence"


# ------------------------------------------------------------------------------------------------
# store ls and store get
# ------------------------------------------------------------------------------------------------


class TestListing:
    def test_ls_lists_the_bucket(self, buckets: S3Client) -> None:
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "ls")

        assert result.exit_code == ExitCode.OK
        assert MANIFEST_KEY in result.stdout

    def test_ls_reports_each_object_as_json(self, buckets: S3Client) -> None:
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        data = envelope_of(invoke("--json", "store", "ls"))["data"]

        assert data["bucket"] == DEV_BUCKET
        assert data["count"] == 1
        assert data["objects"] == [{"key": MANIFEST_KEY, "size": len(MANIFEST_BODY)}]

    def test_ls_takes_a_prefix(self, buckets: S3Client) -> None:
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)
        put_remote_object(buckets, DEV_BUCKET, "reports/sync/run.json", b"{}")

        data = envelope_of(invoke("--json", "store", "ls", "manifests/"))["data"]

        assert [entry["key"] for entry in data["objects"]] == [MANIFEST_KEY]

    def test_ls_reports_each_object_once(self, buckets: S3Client) -> None:
        """Two keyspaces over one bucket must not make one object look like two."""
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        data = envelope_of(invoke("--json", "store", "ls"))["data"]

        assert data["count"] == 1


class TestGetting:
    def test_get_writes_the_object_into_the_local_store(self, buckets: S3Client, dev_data_dir: Path) -> None:
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("store", "get", MANIFEST_KEY)

        assert result.exit_code == ExitCode.OK
        assert (dev_data_dir / "objects" / MANIFEST_KEY).read_bytes() == MANIFEST_BODY

    def test_get_writes_where_it_is_told(self, buckets: S3Client, tmp_path: Path) -> None:
        put_remote_object(buckets, DEV_BUCKET, MANIFEST_KEY, MANIFEST_BODY)
        destination = tmp_path / "out" / "manifest.jsonl"

        data = envelope_of(invoke("--json", "store", "get", MANIFEST_KEY, "-o", str(destination)))["data"]

        assert destination.read_bytes() == MANIFEST_BODY
        assert data["sha256"] == hashlib.sha256(MANIFEST_BODY).hexdigest()
        assert data["destination"] == str(destination)

    def test_get_puts_a_blob_where_the_local_blob_store_keeps_it(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        body = b"a disclosed file"
        digest = hashlib.sha256(body).hexdigest()
        key = f"{BLOB_PREFIX}/sha256/{digest[0:2]}/{digest[2:4]}/{digest}"
        put_remote_object(buckets, DEV_BUCKET, key, body)

        result = invoke("store", "get", key)

        assert result.exit_code == ExitCode.OK
        assert (dev_data_dir / "blobs" / "sha256" / digest[0:2] / digest[2:4] / digest).read_bytes() == body

    def test_getting_an_object_that_is_not_there_says_so(self, buckets: S3Client) -> None:
        result = invoke("--json", "store", "get", MANIFEST_KEY)

        assert result.exit_code == ExitCode.DOMAIN_FAILURE
        assert envelope_of(result)["error"]["code"] == "NOT_FOUND"


# ------------------------------------------------------------------------------------------------
# The surface itself
# ------------------------------------------------------------------------------------------------


class TestTheCommandSurface:
    @pytest.mark.parametrize("subcommand", ["sync", "ls", "get"])
    def test_every_subcommand_renders_its_help(self, subcommand: str) -> None:
        result = invoke("store", subcommand, "--help")

        assert result.exit_code == ExitCode.OK
        assert "Usage" in result.stdout

    def test_store_with_no_subcommand_lists_what_it_can_do(self) -> None:
        result = invoke("store")

        assert "sync" in result.stdout
        assert "ls" in result.stdout
        assert "get" in result.stdout

    def test_an_unknown_subcommand_is_a_usage_error(self) -> None:
        assert invoke("store", "upload").exit_code == ExitCode.USAGE_ERROR

    def test_nothing_prints_a_credential_or_an_objects_contents(
        self, buckets: S3Client, dev_data_dir: Path
    ) -> None:
        """A sync summary counts objects; it never quotes one, and never names a secret."""
        write_local_object(dev_data_dir, MANIFEST_KEY, MANIFEST_BODY)

        result = invoke("--verbose", "store", "sync", "--apply")
        written = result.stdout + result.stderr

        assert MANIFEST_BODY.decode().strip() not in written
        assert "testing" not in written
        assert "AWS_SECRET_ACCESS_KEY" not in written
