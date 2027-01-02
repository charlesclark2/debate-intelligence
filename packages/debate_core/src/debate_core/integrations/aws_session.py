"""One AWS session for every client a process builds as one identity (`v1-e39-t44`).

The pilot's function builds its clients while a student waits for its cold start. A
:class:`boto3.session.Session` of its own for each made every one of them read boto3's data files and
look up the same credentials again: about half of the 0.5 s that building the app's services took. So
:mod:`debate_api.container` makes one :class:`AwsSession` and hands it to each `build_..._client`, and
leaves the clients that neither sign-in nor search needs to :func:`on_first_use`.

It is for one identity. The CLI, whose clients are signed with different profiles, passes none, and each
of its clients keeps a session of its own, so that no profile's credentials reach another's client.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any, cast

import boto3
from botocore.config import Config

__all__ = ["AwsSession", "on_first_use"]


class AwsSession:
    """A boto3 session that may be shared between threads, signed with the process's own role.

    boto3 allows neither a session nor the making of a client to be used from two threads at once, and the
    function makes the client of its counts on a thread of its own while it goes on starting. So one
    client is made at a time. A client, once made, is safe to call from any thread.
    """

    def __init__(self, *, region: str | None) -> None:
        self._session: Any = boto3.session.Session(region_name=region)
        self._making = threading.Lock()

    def client(self, service: str, *, config: Config | None = None, endpoint_url: str | None = None) -> Any:
        with self._making:
            return self._session.client(service, config=config, endpoint_url=endpoint_url)


def on_first_use[Client](build: Callable[[], Client]) -> Client:
    """A stand-in for `build()`'s client, which builds it when one of its calls is first asked for.

    The client is made once, whichever thread asks first. What `build` raises is raised by that first
    call, so nothing that checks a setting belongs in `build`: a wrong setting stops the app at its start.
    """
    return cast(Client, _OnFirstUse(build))


class _OnFirstUse:
    def __init__(self, build: Callable[[], Any]) -> None:
        self._build = build
        self._built: Any = None
        self._building = threading.Lock()

    def __getattr__(self, name: str) -> Any:
        with self._building:
            if self._built is None:
                self._built = self._build()
        return getattr(self._built, name)
