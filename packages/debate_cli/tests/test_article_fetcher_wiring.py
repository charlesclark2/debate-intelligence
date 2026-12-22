"""The container builds the article fetcher production runs: pinned, on the system resolver (v1-e42-t07).

A test that registers `article_fetch_transport` gets a fetcher that looks no name up (the PM's
ruling of 2026-12-21, question 3). This holds the other side: with nothing registered, which is
every run outside a test, the fetcher connects only to the addresses it checked and looks names up
with the real resolver. Nothing is fetched, so no name is looked up.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest

from debate_cli.container import ServiceContainer
from debate_core.application.settings import load_settings

# Imported before pytest-socket is armed: urllib3 (through trafilatura) probes for IPv6 with a socket
# when it is first imported, which building the article fetch would otherwise do inside the test.
from debate_core.integrations import html_extractor as html_extractor
from debate_core.integrations.http_fetcher import HttpArticleFetcher
from debate_core.integrations.public_addresses import SystemResolver


def test_with_no_transport_registered_the_container_builds_a_pinned_fetcher_on_the_system_resolver(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    settings = load_settings(environment="test", overrides={"storage": {"data_dir": tmp_path}})
    container = ServiceContainer(settings_loader=lambda: settings)

    article_fetch = container.article_fetch()
    fetcher = article_fetch._connection  # pyright: ignore[reportPrivateUsage]

    try:
        assert isinstance(fetcher, HttpArticleFetcher)
        assert fetcher.pins_connections
        assert isinstance(fetcher.resolver, SystemResolver)
    finally:
        asyncio.run(fetcher.aclose())
