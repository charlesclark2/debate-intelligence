"""A client a page waits for gives up in time, and clients are made one at a time (`v1-e39-t44`)."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest

from debate_core.integrations.aws_session import AwsSession
from debate_core.integrations.s3.client import build_s3_client


@pytest.fixture(autouse=True)
def made_up_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "made-up")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "made-up")
    monkeypatch.delenv("AWS_PROFILE", raising=False)


@pytest.mark.parametrize("shared", [True, False], ids=["a-shared-session", "its-own-session"])
def test_a_client_a_request_waits_for_gives_up_in_time(shared: bool) -> None:
    session = AwsSession(region="us-east-1") if shared else None

    client: Any = build_s3_client(region="us-east-1", session=session, for_a_request=True)

    config = client.meta.config
    assert (config.connect_timeout, config.read_timeout) == (5, 10)
    assert config.retries["total_max_attempts"] == 3


def test_any_other_client_keeps_botocores_own_limits() -> None:
    client: Any = build_s3_client(region="us-east-1")

    assert (client.meta.config.connect_timeout, client.meta.config.read_timeout) == (60, 60)


def test_one_client_is_made_from_the_shared_session_at_a_time(monkeypatch: pytest.MonkeyPatch) -> None:
    session = AwsSession(region="us-east-1")
    another_came_in = threading.Event()
    being_made: list[str] = []
    most_at_once: list[int] = []

    def make(service: str, **_: object) -> str:
        being_made.append(service)
        most_at_once.append(len(being_made))
        if len(being_made) > 1:
            another_came_in.set()
        another_came_in.wait(timeout=0.2)
        being_made.remove(service)
        return service

    monkeypatch.setattr(session, "_session", type("Session", (), {"client": staticmethod(make)}))

    with ThreadPoolExecutor(2) as threads:
        made = list(threads.map(session.client, ("s3", "dynamodb")))

    assert (made, max(most_at_once)) == (["s3", "dynamodb"], 1)
