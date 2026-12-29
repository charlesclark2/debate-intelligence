"""One world after another in one process: botocore's service models pass between them, nothing else does.

The worlds share botocore's loader (`v1-e40-t54`, `..one_botocore_loader`), because reading the
service models again for every session was the largest part of these tests' CPU time. A loader holds what
botocore ships on disk. A credential, a profile, an endpoint and an event hook belong to a session or a
client, and one of those passed on would let a test pass or fail by the test that ran before it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

import boto3
import botocore.session
import pytest
from botocore.loaders import JSONFileLoader
from tests.fixtures.parse_pipeline.build_parse_world import WEEKS

from debate_cli.exit_codes import ExitCode
from debate_core.application.errors import StoreProfileNotConfigured
from debate_core.integrations.s3 import build_s3_client

World = Any
"""`conftest.py`'s world, which a test module cannot import by name."""

WEEK_1: Final = WEEKS[0].snapshot
PROFILE: Final = "debate-dev-evidence"
ONLY_THE_FIRST: Final = "a-profile-only-the-first-world-has"
ELSEWHERE: Final = "https://s3.eu-west-1.amazonaws.com"


def publishes_a_week(world: World) -> None:
    """Pull and publish one week, as `caselist pull` does: every client a command builds is built."""
    world.listing(WEEK_1)
    pulled = world.pull()
    assert pulled["exit_code"] == ExitCode.OK, pulled
    assert world.object_keys("manifests/"), "the premise: the pull wrote to the bucket"


def test_a_worlds_profile_endpoint_credentials_and_hooks_are_not_found_in_the_next(
    open_world: Any, tmp_path: Path
) -> None:
    heard: list[str] = []

    def hook(event_name: str, **_: object) -> None:
        heard.append(event_name)

    with pytest.MonkeyPatch.context() as patched, open_world(tmp_path / "first", patched) as first:
        patched.delenv("AWS_DEFAULT_REGION")  # it would win over the profile's region
        (first.root / "aws-config").write_text(
            f"[profile {PROFILE}]\nregion = eu-west-1\nendpoint_url = {ELSEWHERE}\n"
            f"[profile {ONLY_THE_FIRST}]\nregion = eu-west-1\n",
            encoding="utf-8",
        )
        session: Any = boto3.session.Session(profile_name=PROFILE)
        session.events.register("before-parameter-build.s3", hook)
        client = session.client("s3")
        client.list_buckets()
        assert heard, "the premise: the hook is called in its own world"
        assert (client.meta.region_name, client.meta.endpoint_url) == ("eu-west-1", ELSEWHERE)
        assert build_s3_client(profile=ONLY_THE_FIRST).meta.region_name == "eu-west-1"
        first_key = session.get_credentials().access_key

    heard.clear()
    with pytest.MonkeyPatch.context() as patched, open_world(tmp_path / "second", patched) as second:
        session = boto3.session.Session(profile_name=PROFILE)
        client = session.client("s3")
        client.list_buckets()
        publishes_a_week(second)

        assert heard == [], "a hook of the first world was called in the second"
        assert client.meta.region_name == "us-east-1"
        assert client.meta.endpoint_url != ELSEWHERE
        assert session.get_credentials().access_key != first_key
        with pytest.raises(StoreProfileNotConfigured):
            build_s3_client(profile=ONLY_THE_FIRST)


def test_a_world_after_another_reads_no_service_model_from_disk(
    open_world: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    read: list[str] = []
    load_file = JSONFileLoader.load_file

    def recorded(self: JSONFileLoader, file_path: str) -> Any:
        read.append(file_path)
        return load_file(self, file_path)

    monkeypatch.setattr(JSONFileLoader, "load_file", recorded)
    searched: list[list[str]] = []
    for folder in ("first", "second"):
        read.clear()
        with pytest.MonkeyPatch.context() as patched, open_world(tmp_path / folder, patched) as world:
            publishes_a_week(world)
            searched.append(list(botocore.session.Session().get_component("data_loader").search_paths))

    assert read == [], "the second world read these again"
    assert searched[0] == searched[1], "the first world's sessions changed where the second's look"
