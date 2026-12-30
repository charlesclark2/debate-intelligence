"""The landscape reports of earlier topics, read from the evidence bucket (`v1-e39-t39`).

:class:`S3EarlierReports` is the evidence store with one read more, a file's first bytes, and with threads of
its own. The landscape pages read six reports' `Topic` rows at once, and the event loop's shared pool has six
threads on the search pilot's function: reads that hung there would leave none for the newest reports.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import Executor
from pathlib import Path
from typing import TYPE_CHECKING

from debate_core.application.ports.evidence_store import ObjectInfo, ObjectKey, validate_object_key
from debate_core.integrations.s3.errors import mapped_s3_errors
from debate_core.integrations.s3.object_store import S3EvidenceObjectStore

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

__all__ = ["S3EarlierReports"]


class S3EarlierReports(S3EvidenceObjectStore):
    """The evidence bucket's files, whole or their first bytes, each read on a thread of `threads`."""

    def __init__(self, *, bucket: str, client: S3Client, threads: Executor) -> None:
        super().__init__(bucket=bucket, client=client)
        self._threads = threads

    async def get_file(self, key: ObjectKey, destination: Path) -> ObjectInfo:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            self._threads, self._get_file, validate_object_key(key), destination
        )

    async def first_bytes(self, key: ObjectKey, count: int) -> bytes:
        """The file's first `count` bytes, or all of a shorter one, in one request.

        Part of a file has no digest to check. An empty file has no first byte, and S3 refuses the range
        (`StoreUnavailable`).
        """
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._threads, self._first_bytes, validate_object_key(key), count)

    def _first_bytes(self, key: ObjectKey, count: int) -> bytes:
        with mapped_s3_errors(self._call("GetObject", key)):
            found = self._client.get_object(Bucket=self._bucket, Key=key, Range=f"bytes=0-{count - 1}")
            return found["Body"].read()
