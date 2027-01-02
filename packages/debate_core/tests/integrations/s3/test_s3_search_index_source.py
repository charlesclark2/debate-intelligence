"""`S3SearchIndexSource` against moto: the pointer and the suppression list by conditional GET, a manifest
whole, an object in pieces over several connections (`v1-e39-t44`).

moto answers in-process; nothing reaches AWS. Every object is synthetic bytes.
"""

from __future__ import annotations

import io
import threading
from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING, Any, NoReturn, cast

import pytest
from botocore.exceptions import ClientError

from debate_core.application.caselist.suppression import SUPPRESSION_LIST_KEY
from debate_core.application.errors import NotFound, StoreAccessDenied, StoreUnavailable
from debate_core.application.ports.search_index_source import SUPPRESSION_LIST_MAX_BYTES
from debate_core.domain.search_index import SEARCH_INDEX_POINTER_KEY
from debate_core.integrations.s3 import S3SearchIndexSource, search_index_source
from debate_core.integrations.s3.search_index_source import POINTER_MAX_BYTES

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

POINTER = b'{"pointer_version": 1, "synthetic": true}\n'
OBJECT_KEY = "reports/tub/search/0123456789abcdef/search-index.sqlite.gz"
MANIFEST_KEY = "reports/tub/search/0123456789abcdef/manifest.json"


@pytest.fixture
def source(evidence_bucket: str, s3_client: S3Client) -> S3SearchIndexSource:
    return S3SearchIndexSource(bucket=evidence_bucket, client=s3_client)


def test_the_pointer_is_read_with_its_entity_tag(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(Bucket=evidence_bucket, Key=SEARCH_INDEX_POINTER_KEY, Body=POINTER)

    read = source.read_pointer(if_none_match=None)

    assert read.body == POINTER
    assert read.etag == s3_client.head_object(Bucket=evidence_bucket, Key=SEARCH_INDEX_POINTER_KEY)["ETag"]


def test_an_unchanged_pointer_comes_back_as_unchanged_with_no_body(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(Bucket=evidence_bucket, Key=SEARCH_INDEX_POINTER_KEY, Body=POINTER)
    first = source.read_pointer(if_none_match=None)

    again = source.read_pointer(if_none_match=first.etag)

    assert again.unchanged and again.body is None
    assert again.etag == first.etag


def test_a_rewritten_pointer_comes_back_whole_with_its_new_tag(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(Bucket=evidence_bucket, Key=SEARCH_INDEX_POINTER_KEY, Body=POINTER)
    first = source.read_pointer(if_none_match=None)
    s3_client.put_object(Bucket=evidence_bucket, Key=SEARCH_INDEX_POINTER_KEY, Body=POINTER + b" ")

    again = source.read_pointer(if_none_match=first.etag)

    assert again.body == POINTER + b" "
    assert again.etag != first.etag


def test_no_pointer_is_not_found(source: S3SearchIndexSource) -> None:
    with pytest.raises(NotFound):
        source.read_pointer(if_none_match=None)


def test_a_pointer_far_larger_than_a_pointer_is_refused(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(
        Bucket=evidence_bucket, Key=SEARCH_INDEX_POINTER_KEY, Body=b" " * (POINTER_MAX_BYTES + 1)
    )

    with pytest.raises(ValueError, match="longer than"):
        source.read_pointer(if_none_match=None)


def test_a_manifest_is_read_whole_up_to_the_limit(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(Bucket=evidence_bucket, Key=MANIFEST_KEY, Body=b"x" * 100)

    assert source.read_object(MANIFEST_KEY, max_bytes=100) == b"x" * 100
    with pytest.raises(ValueError, match="longer than 99 bytes"):
        source.read_object(MANIFEST_KEY, max_bytes=99)


def test_an_object_is_streamed_in_chunks_that_join_to_its_bytes(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    body = bytes(range(256)) * 9000
    s3_client.put_object(Bucket=evidence_bucket, Key=OBJECT_KEY, Body=body)

    chunks = list(source.stream_object(OBJECT_KEY))

    assert len(chunks) == 3
    assert b"".join(chunks) == body


# The object in pieces (`v1-e39-t44`) -------------------------------------------------------------


class AskedFor:
    """The client, remembering every object read, with something to do to each before it is sent."""

    def __init__(self, client: S3Client, before: Callable[[int, dict[str, Any]], None] | None = None) -> None:
        self._client: Any = client
        self._before = before
        self.reads: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def get_object(self, **arguments: Any) -> Any:
        with self._lock:
            self.reads.append(dict(arguments))
            number = len(self.reads)
        if self._before is not None:
            self._before(number, arguments)
        return self._client.get_object(**arguments)


@pytest.fixture
def small_pieces(monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr(search_index_source, "PIECE_BYTES", 1000)
    return 1000


@pytest.fixture(autouse=True)
def no_thread_outlives_its_test() -> Iterator[None]:
    yield
    assert piece_threads() == []


def piece_threads() -> list[str]:
    prefix = search_index_source.PIECE_THREAD_NAME
    return [thread.name for thread in threading.enumerate() if thread.name.startswith(prefix)]


def test_an_object_is_asked_for_in_ranges_of_the_first_answers_tag_and_never_by_version(
    evidence_bucket: str, s3_client: S3Client, small_pieces: int
) -> None:
    """Naming a version needs `s3:GetObjectVersion`, which the function's role leaves out on purpose."""
    body = bytes(range(256)) * 20
    s3_client.put_object(Bucket=evidence_bucket, Key=OBJECT_KEY, Body=body)
    tag = s3_client.head_object(Bucket=evidence_bucket, Key=OBJECT_KEY)["ETag"]
    client = AskedFor(s3_client)
    source = S3SearchIndexSource(bucket=evidence_bucket, client=cast("S3Client", client))

    assert b"".join(source.stream_object(OBJECT_KEY)) == body

    whole = {"Bucket": evidence_bucket, "Key": OBJECT_KEY}
    ranges = [f"bytes={start}-{min(start + small_pieces, len(body)) - 1}" for start in range(0, 5120, 1000)]
    assert client.reads[0] == {**whole, "Range": "bytes=0-999"}
    assert sorted(client.reads[1:], key=lambda read: int(read["Range"][6:].split("-")[0])) == [
        {**whole, "Range": one, "IfMatch": tag} for one in ranges[1:]
    ]


def test_an_object_rewritten_while_it_is_read_is_refused_and_every_thread_has_ended(
    evidence_bucket: str, s3_client: S3Client, small_pieces: int
) -> None:
    s3_client.put_object(Bucket=evidence_bucket, Key=OBJECT_KEY, Body=b"a" * 5 * small_pieces)
    rewritten = threading.Lock()

    def rewrite(number: int, _arguments: dict[str, Any]) -> None:
        with rewritten:
            if number == 2:
                s3_client.put_object(Bucket=evidence_bucket, Key=OBJECT_KEY, Body=b"b" * 5 * small_pieces)

    client = cast("S3Client", AskedFor(s3_client, rewrite))
    source = S3SearchIndexSource(bucket=evidence_bucket, client=client)
    read = bytearray()

    with pytest.raises(StoreUnavailable, match="PreconditionFailed"):
        for chunk in source.stream_object(OBJECT_KEY):
            read += chunk

    assert piece_threads() == []
    assert b"b" not in read


def test_a_server_that_answers_the_whole_object_instead_of_a_range_is_read_on_one_connection(
    evidence_bucket: str, s3_client: S3Client, small_pieces: int
) -> None:
    body = bytes(range(256)) * 20
    s3_client.put_object(Bucket=evidence_bucket, Key=OBJECT_KEY, Body=body)
    client = AskedFor(s3_client, lambda _number, arguments: arguments.pop("Range"))
    source = S3SearchIndexSource(bucket=evidence_bucket, client=cast("S3Client", client))

    assert b"".join(source.stream_object(OBJECT_KEY)) == body
    assert len(client.reads) == 1


class MadeUpObject:
    """An object of `pieces` pieces of 1,000 bytes, each of its own letter, whose bodies a test may hold."""

    def __init__(self, pieces: int, before_body: Callable[[int], None] = lambda _piece: None) -> None:
        self.bytes = b"".join(bytes([65 + piece]) * 1000 for piece in range(pieces))
        self.asked: list[int] = []
        self.read: list[int] = []
        self._before_body = before_body

    def get_object(self, **arguments: Any) -> dict[str, Any]:
        first, last = (int(end) for end in arguments["Range"].removeprefix("bytes=").split("-"))
        last = min(last, len(self.bytes) - 1)
        piece = first // 1000
        self.asked.append(piece)
        made_up = self

        class Body(io.BytesIO):
            def read(self, size: int | None = -1) -> bytes:
                if self.tell() == 0:
                    made_up._before_body(piece)
                    made_up.read.append(piece)
                return super().read(size)

        return {
            "Body": Body(self.bytes[first : last + 1]),
            "ETag": '"made-up"',
            "ContentRange": f"bytes {first}-{last}/{len(self.bytes)}",
        }


@pytest.mark.usefixtures("small_pieces")
def test_pieces_join_in_order_when_a_later_one_arrives_first() -> None:
    """The second piece's bytes come only once the fourth's have: both are being read at the same time."""
    fourth_came = threading.Event()

    def hold(piece: int) -> None:
        if piece == 1:
            assert fourth_came.wait(30), "the fourth piece is not asked for while the second is on its way"
        if piece == 3:
            fourth_came.set()

    made_up = MadeUpObject(6, hold)
    source = S3SearchIndexSource(bucket="made-up", client=cast("S3Client", made_up))

    assert b"".join(source.stream_object(OBJECT_KEY)) == made_up.bytes
    assert made_up.read.index(3) < made_up.read.index(1)


@pytest.mark.usefixtures("small_pieces")
def test_a_reader_that_stops_taking_pieces_is_sent_few_more_and_closing_ends_every_thread() -> None:
    """Memory's bound: whatever the reader does, no more than `PIECES_AHEAD` pieces wait for it."""
    ahead = search_index_source.PIECES_AHEAD
    last_allowed = threading.Event()

    def note(piece: int) -> None:
        if piece == ahead:
            last_allowed.set()

    made_up = MadeUpObject(25, note)
    chunks = S3SearchIndexSource(bucket="made-up", client=cast("S3Client", made_up)).stream_object(OBJECT_KEY)

    assert next(iter(chunks)) == b"A" * 1000
    assert last_allowed.wait(30), "the pieces ahead are not fetched while the reader works"
    cast(Any, chunks).close()

    assert piece_threads() == []
    assert sorted(made_up.asked) == list(range(ahead + 1))


@pytest.mark.usefixtures("small_pieces")
@pytest.mark.parametrize("wrong", ["a piece of another range", "the whole object", "a short piece"])
def test_a_later_answer_that_is_not_the_piece_asked_for_is_refused(wrong: str) -> None:
    class Wrong(MadeUpObject):
        def get_object(self, **arguments: Any) -> dict[str, Any]:
            answer = super().get_object(**arguments)
            if arguments["Range"] == "bytes=2000-2999":
                if wrong == "a piece of another range":
                    return super().get_object(**{**arguments, "Range": "bytes=3000-3999"})
                if wrong == "the whole object":
                    del answer["ContentRange"]
                else:
                    answer["Body"] = io.BytesIO(b"C" * 999)
            return answer

    source = S3SearchIndexSource(bucket="made-up", client=cast("S3Client", Wrong(5)))

    with pytest.raises(StoreUnavailable, match="not the piece"):
        list(source.stream_object(OBJECT_KEY))


def test_a_missing_object_is_not_found_when_the_stream_starts(source: S3SearchIndexSource) -> None:
    with pytest.raises(NotFound):
        next(iter(source.stream_object(OBJECT_KEY)))


def test_a_key_that_is_not_an_object_key_is_refused_unasked(source: S3SearchIndexSource) -> None:
    with pytest.raises(ValueError, match="not an evidence object key"):
        source.read_object("reports/../raw/x", max_bytes=10)


# ------------------------------------------------------------------------------------------------
# The suppression list (v1-e39-t07)
# ------------------------------------------------------------------------------------------------

LIST = b'{"synthetic":"line one"}\n{"synthetic":"line two"}\n'


def test_the_suppression_list_is_read_with_its_entity_tag_and_an_unchanged_one_costs_no_body(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(Bucket=evidence_bucket, Key=SUPPRESSION_LIST_KEY, Body=LIST)

    first = source.read_suppression_list(if_none_match=None)
    again = source.read_suppression_list(if_none_match=first.etag)

    assert first.body == LIST
    assert first.etag == s3_client.head_object(Bucket=evidence_bucket, Key=SUPPRESSION_LIST_KEY)["ETag"]
    assert again.unchanged and again.etag == first.etag


def test_a_list_that_does_not_exist_has_no_lines(source: S3SearchIndexSource) -> None:
    """To a caller that may list, as moto's is; the function's role may not, and gets AccessDenied."""
    read = source.read_suppression_list(if_none_match=None)

    assert read.body == b""
    assert read.etag is None


def test_a_list_the_role_may_not_read_is_refused_as_access_denied(evidence_bucket: str) -> None:
    class Refusing:
        def get_object(self, **_: object) -> NoReturn:
            raise ClientError({"Error": {"Code": "AccessDenied", "Message": "synthetic"}}, "GetObject")

    source = S3SearchIndexSource(bucket=evidence_bucket, client=cast("S3Client", Refusing()))

    with pytest.raises(StoreAccessDenied):
        source.read_suppression_list(if_none_match=None)


def test_a_list_past_its_limit_is_refused(
    source: S3SearchIndexSource, s3_client: S3Client, evidence_bucket: str
) -> None:
    s3_client.put_object(
        Bucket=evidence_bucket, Key=SUPPRESSION_LIST_KEY, Body=b"\n" * (SUPPRESSION_LIST_MAX_BYTES + 1)
    )

    with pytest.raises(ValueError, match="longer than"):
        source.read_suppression_list(if_none_match=None)
