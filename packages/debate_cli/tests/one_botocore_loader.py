"""Every botocore session a CLI test opens reads the service models through one loader (`v1-e40-t54`).

A command opens a boto3 session for each client it builds, so that no two adapters share a credential
(`debate_core.integrations.s3.client`). botocore gives each session a loader of its own, and a new
loader lists every service's folder and reads the service models from disk again: a quarter to a third
of the CPU time of each bucket-mode test, which opens 14 to 21 sessions.

:func:`sessions_share_one_loader` hands every session one loader, through botocore's own two hooks for
that: `botocore.register_initializer`, called with each new session, and
`Session.register_component`. The session, its credentials, profile, region and event hooks stay each
session's own. A loader holds none of them, only what botocore and boto3 ship on disk, and botocore
already shares one between all the clients of a session.

`bucket_mode/test_worlds_share_only_botocores_service_models.py` checks both halves.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import boto3
import botocore
from botocore.loaders import Loader

__all__ = ["sessions_share_one_loader"]


class _SharedLoader(Loader):
    """botocore's loader, whose search path no session can change for the next.

    Every `boto3.session.Session` appends boto3's own data folder to the list its loader gives it. A
    shared list would grow by one folder with every session, so each is given a copy, and the folder is
    on the path from the start.
    """

    @property
    def search_paths(self) -> list[str]:
        return list(super().search_paths)


_THE_LOADER = _SharedLoader(extra_search_paths=[str(Path(boto3.__file__).parent / "data")])
"""This test process's. It reads `AWS_DATA_PATH` for no session; no CLI test sets it."""


def _share(session: Any) -> None:
    session.register_component("data_loader", _THE_LOADER)


@contextlib.contextmanager
def sessions_share_one_loader() -> Iterator[None]:
    """Every botocore session opened inside the block uses this process's one loader."""
    botocore.register_initializer(_share)
    try:
        yield
    finally:
        botocore.unregister_initializer(_share)
