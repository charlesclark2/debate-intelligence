"""The pilot's published search index, read from the evidence bucket (`v1-e39-t06`).

The bucket implementation of
:class:`~debate_core.application.ports.search_index_source.SearchIndexSource`: three kinds of
`GetObject` under `reports/tub/search/`, the only calls the function's role allows there (ADR-0019,
The function's role). No `ListBucket`, so a missing key is refused as `AccessDenied` by S3 rather
than answered `NoSuchKey`; either way the holder gets a
:class:`~debate_core.application.errors.DomainError` and keeps what it has.

* The pointer is read with `If-None-Match` and the entity tag of the last read, and S3's `304`
  comes back as an unchanged :class:`~debate_core.application.ports.search_index_source.PointerRead`
  with no body.
* A manifest is read whole, up to the size the caller allows.
* The compressed object is read in pieces over several connections at once (`v1-e39-t44`), handed on in
  order, a megabyte at a time, and never held whole.
* The suppression list, `manifests/_suppression/suppression-list.jsonl`, is read as the pointer is,
  by conditional GET (`v1-e39-t07`). The role may `s3:GetObject` that one key and nothing else under
  `manifests/`. A list that does not exist has no lines: S3 answers `NoSuchKey` only to a caller
  that may list, so to the function a missing list is `AccessDenied`, refused like any other failure.

A backfile season's holder reads its own pointer, `reports/tub/search/seasons/<season>.json`
(`v1-e39-t18`): `pointer_key` names it, and everything else is read as for `current.json`, under the
same grant.

## The object in pieces

One connection to S3 brings a function about 86 MB/s, whatever its memory, and the first search after a
cold start waits for the whole object (ADR-0019 (c) 7). So :meth:`S3SearchIndexSource.stream_object` asks
for it in ranges of :data:`PIECE_BYTES` over :data:`CONNECTIONS` connections, each on a thread of its own.

* **The first answer says what the object is**: its size, and its entity tag. Every later request names that
  tag with `If-Match`, so an object rewritten in between is refused (`412`) rather than joined from two.
  None names a version: S3 then asks for `s3:GetObjectVersion`, which the function's role leaves out on
  purpose (the PM's ruling of 2027-01-01). The holder's sha256 is the check that the pieces are the object.
* **Memory is bounded** whatever the reader does: no more than :data:`PIECES_AHEAD` pieces are asked for
  before the reader takes the next one, so at most `PIECES_AHEAD + 1` pieces are held, 56 MiB.
* **Nothing outlives the iterator.** When a piece fails, or the reader closes the iterator, the pieces not
  begun are dropped, those being read stop at their next megabyte, and every thread has ended before the
  error or the close returns: Lambda freezes the environment once the request is answered. A connection that
  has stalled is waited for no longer than its client's own timeouts (`for_a_request` of
  :func:`~debate_core.integrations.s3.client.build_s3_client`).
* An object no longer than one piece is one request. A server that answers the first request with the whole
  object is read to its end on that one connection.

Every call runs inside :func:`~debate_core.integrations.s3.errors.mapped_s3_errors`, so nothing
botocore raises leaves this module.
"""

from __future__ import annotations

import re
import threading
from collections import deque
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from typing import TYPE_CHECKING, Any, Final

from botocore.exceptions import ClientError

from debate_core.application.caselist.suppression import SUPPRESSION_LIST_KEY
from debate_core.application.errors import StoreUnavailable
from debate_core.application.ports.evidence_store import validate_object_key
from debate_core.application.ports.search_index_source import SUPPRESSION_LIST_MAX_BYTES, PointerRead
from debate_core.domain.search_index import SEARCH_INDEX_POINTER_KEY
from debate_core.integrations.s3.client import build_s3_client
from debate_core.integrations.s3.errors import S3Call, mapped_s3_errors

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

__all__ = [
    "CONNECTIONS",
    "PIECES_AHEAD",
    "PIECE_BYTES",
    "PIECE_THREAD_NAME",
    "POINTER_MAX_BYTES",
    "S3SearchIndexSource",
]

POINTER_MAX_BYTES: Final = 64 * 1024
"""A pointer is under a kilobyte; one far larger is not a pointer."""

CONNECTIONS: Final = 4
"""How many connections an object is read over (the PM's ruling of 2027-01-01 on `v1-e39-t44`)."""

PIECE_BYTES: Final[int] = 8 * 1024 * 1024
"""How much of the object one request asks for."""

PIECES_AHEAD: Final = CONNECTIONS + 2
"""How many pieces may be asked for, or wait, beyond the one being handed on: every connection busy, and two
ready so that a slow one does not stop the reader at once."""

PIECE_THREAD_NAME: Final = "search-index-piece"

_CONTENT_RANGE: Final = re.compile(r"bytes (\d+)-(\d+)/(\d+)")
_STREAM_CHUNK: Final = 1024 * 1024
_NOT_MODIFIED: Final = frozenset({"304", "NotModified"})
_NO_SUCH_KEY: Final = frozenset({"404", "NoSuchKey"})
_ENTITY: Final = "search index object"


class S3SearchIndexSource:
    """A :class:`~debate_core.application.ports.search_index_source.SearchIndexSource` on one bucket.

    Also the function's :class:`~debate_core.application.ports.search_index_source.SuppressionListSource`,
    on the same bucket and client.
    """

    def __init__(
        self,
        *,
        bucket: str,
        region: str | None = None,
        client: S3Client | None = None,
        pointer_key: str = SEARCH_INDEX_POINTER_KEY,
    ) -> None:
        """`pointer_key` is the pointer :meth:`read_pointer` reads: `current.json`, or a season's."""
        self._bucket = bucket
        self._client = client if client is not None else build_s3_client(region=region)
        self._pointer_key = validate_object_key(pointer_key)

    @property
    def pointer_key(self) -> str:
        """The pointer :meth:`read_pointer` reads."""
        return self._pointer_key

    def read_pointer(self, *, if_none_match: str | None) -> PointerRead:
        arguments: dict[str, Any] = {"Bucket": self._bucket, "Key": self._pointer_key}
        if if_none_match is not None:
            arguments["IfNoneMatch"] = if_none_match
        with mapped_s3_errors(self._call(self._pointer_key)):
            try:
                response = self._client.get_object(**arguments)
            except ClientError as error:
                if _code_of(error) in _NOT_MODIFIED:
                    return PointerRead(body=None, etag=if_none_match)
                raise
            body = _read_at_most(response, POINTER_MAX_BYTES)
            etag = response.get("ETag")
        return PointerRead(body=body, etag=etag)

    def read_suppression_list(self, *, if_none_match: str | None) -> PointerRead:
        arguments: dict[str, Any] = {"Bucket": self._bucket, "Key": SUPPRESSION_LIST_KEY}
        if if_none_match is not None:
            arguments["IfNoneMatch"] = if_none_match
        with mapped_s3_errors(self._call(SUPPRESSION_LIST_KEY)):
            try:
                response = self._client.get_object(**arguments)
            except ClientError as error:
                code = _code_of(error)
                if code in _NOT_MODIFIED:
                    return PointerRead(body=None, etag=if_none_match)
                if code in _NO_SUCH_KEY:
                    return PointerRead(body=b"", etag=None)
                raise
            body = _read_at_most(response, SUPPRESSION_LIST_MAX_BYTES)
            etag = response.get("ETag")
        return PointerRead(body=body, etag=etag)

    def read_object(self, key: str, *, max_bytes: int) -> bytes:
        key = validate_object_key(key)
        with mapped_s3_errors(self._call(key)):
            response = self._client.get_object(Bucket=self._bucket, Key=key)
            return _read_at_most(response, max_bytes)

    def stream_object(self, key: str) -> Iterator[bytes]:
        """The object's bytes in order, a megabyte at most at a time (module docstring)."""
        key = validate_object_key(key)
        call = self._call(key)
        with mapped_s3_errors(call):
            first: Any = self._client.get_object(
                Bucket=self._bucket, Key=key, Range=f"bytes=0-{PIECE_BYTES - 1}"
            )
        given = first.get("ContentRange")
        if given is None:
            yield from _whole_body(first["Body"], call)
            return
        total = _object_bytes(given, call)
        tag = first.get("ETag")
        if tag is None:
            first["Body"].close()
            raise StoreUnavailable(call.operation, call.resource, "an answer without an entity tag")
        stop = threading.Event()

        def later_piece(start: int) -> list[bytes]:
            if stop.is_set():
                return []
            last = min(start + PIECE_BYTES, total) - 1
            with mapped_s3_errors(call):
                answer = self._client.get_object(
                    Bucket=self._bucket, Key=key, Range=f"bytes={start}-{last}", IfMatch=tag
                )
            return _piece(answer, start, last, total, stop, call)

        pieces: deque[Future[list[bytes]]] = deque()
        threads = ThreadPoolExecutor(CONNECTIONS, thread_name_prefix=PIECE_THREAD_NAME)
        try:
            pieces.append(threads.submit(_piece, first, 0, min(PIECE_BYTES, total) - 1, total, stop, call))
            next_start = PIECE_BYTES
            while pieces:
                while next_start < total and len(pieces) <= PIECES_AHEAD:
                    pieces.append(threads.submit(later_piece, next_start))
                    next_start += PIECE_BYTES
                chunks = pieces.popleft().result()
                chunks.reverse()
                while chunks:
                    yield chunks.pop()
        finally:
            stop.set()
            threads.shutdown(wait=True, cancel_futures=True)
            first["Body"].close()

    def _call(self, key: str) -> S3Call:
        return S3Call(operation="GetObject", bucket=self._bucket, entity=_ENTITY, key=key, s3_key=key)


def _object_bytes(content_range: str, call: S3Call) -> int:
    """The whole object's size, from the first answer's `Content-Range`."""
    given = _CONTENT_RANGE.fullmatch(content_range)
    if given is None:
        raise StoreUnavailable(call.operation, call.resource, "an answer whose range cannot be read")
    return int(given[3])


def _whole_body(body: Any, call: S3Call) -> Iterator[bytes]:
    try:
        while True:
            with mapped_s3_errors(call):
                chunk = body.read(_STREAM_CHUNK)
            if not chunk:
                return
            yield chunk
    finally:
        body.close()


def _piece(
    answer: Any, start: int, last: int, total: int, stop: threading.Event, call: S3Call
) -> list[bytes]:
    """One answer's bytes, `start` to `last` of the object. Cut short, and not used, once `stop` is set."""
    body = answer["Body"]
    try:
        chunks: list[bytes] = []
        left = last - start + 1
        fits = answer.get("ContentRange") == f"bytes {start}-{last}/{total}"
        while fits and left > 0 and not stop.is_set():
            with mapped_s3_errors(call):
                chunk = body.read(min(_STREAM_CHUNK, left))
            left -= len(chunk)
            fits = bool(chunk)
            chunks.append(chunk)
    finally:
        body.close()
    if not fits:
        raise StoreUnavailable(call.operation, call.resource, "an answer that is not the piece asked for")
    return chunks


def _code_of(error: ClientError) -> str:
    code = error.response.get("Error", {}).get("Code", "")
    return code or str(error.response.get("ResponseMetadata", {}).get("HTTPStatusCode", ""))


def _read_at_most(response: Any, limit: int) -> bytes:
    """The object's body, or :class:`ValueError` once it runs past `limit` bytes."""
    body = response["Body"]
    try:
        if int(response.get("ContentLength", 0)) > limit:
            raise ValueError(f"the object is longer than {limit} bytes")
        data: bytes = body.read(limit + 1)
    finally:
        body.close()
    if len(data) > limit:
        raise ValueError(f"the object is longer than {limit} bytes")
    return data
