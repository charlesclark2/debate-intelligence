"""The published index's object, compressed and read back (`v1-e39-t33`).

The expected streams are `backports.zstd`'s and the standard library's gzip, made here from invented
bytes; the decoders are fed them in the pieces a bucket's reads come in.
"""

from __future__ import annotations

import gzip
import os
import random
from collections.abc import Mapping
from pathlib import Path
from typing import Final

import pytest
from backports import zstd

from debate_core.application.ports.search_index_object import UnreadableIndexObject
from debate_core.integrations.local.search_index import SqliteSearchIndexWriter
from debate_core.integrations.local.search_index_object import ZSTD_LEVEL, object_decoder

MEBIBYTE: Final = 1024 * 1024
CONTENT: Final = random.Random(33).randbytes(200_000) + b"invented words " * 200_000
"""3.2 MB: part of it compresses to almost nothing and part of it not at all."""

GZIP_FORMATS: Final = (1, 2, 3)
CHECKSUMMED: Final[Mapping[int, int]] = {zstd.CompressionParameter.checksum_flag: 1}

LEVEL_NINE_THREADED: Final[Mapping[int, int]] = {
    zstd.CompressionParameter.compression_level: 9,
    zstd.CompressionParameter.checksum_flag: 1,
    zstd.CompressionParameter.nb_workers: 1,
}


def stream_for(format_version: int) -> bytes:
    if format_version in GZIP_FORMATS:
        return gzip.compress(CONTENT, mtime=0)
    return zstd.compress(CONTENT, options=CHECKSUMMED)


def decoded(format_version: int, stream: bytes, size: int) -> tuple[bytes, bool]:
    """What a new decoder gives for `stream` fed `size` bytes at a time, and whether it ended."""
    decoder = object_decoder(format_version)
    chunks = (stream[start : start + size] for start in range(0, len(stream), size))
    content = b"".join(piece for chunk in chunks for piece in decoder.decode(chunk))
    return content, decoder.finished


@pytest.mark.parametrize("format_version", [1, 2, 3, 4])
@pytest.mark.parametrize("size", [997, 65_536, 10 * MEBIBYTE], ids=["odd", "64 KiB", "whole"])
def test_each_formats_object_reads_back_whole_however_it_is_split(format_version: int, size: int) -> None:
    assert decoded(format_version, stream_for(format_version), size) == (CONTENT, True)


@pytest.mark.parametrize("format_version", [3, 4])
def test_a_piece_is_never_more_than_a_mebibyte_and_is_made_only_when_asked_for(format_version: int) -> None:
    zeros = bytes(8 * MEBIBYTE)
    stream = gzip.compress(zeros, mtime=0) if format_version == 3 else zstd.compress(zeros)
    assert len(stream) < 10_000, "one read of the bucket holds all of it"
    decoder = object_decoder(format_version)

    pieces = decoder.decode(stream)

    assert 0 < len(next(pieces)) <= MEBIBYTE
    assert not decoder.finished, "the rest is not decompressed yet"
    sizes = [len(piece) for piece in pieces]
    assert max(sizes) <= MEBIBYTE
    assert decoder.finished


@pytest.mark.parametrize("format_version", [3, 4])
def test_an_object_cut_short_never_finishes(format_version: int) -> None:
    content, finished = decoded(format_version, stream_for(format_version)[:-1], 65_536)
    assert content == CONTENT, "only the stream's own check at its end is missing"
    assert not finished


@pytest.mark.parametrize("format_version", [3, 4])
@pytest.mark.parametrize("after", [b"\x00", b"another stream"], ids=["a byte", "another whole stream"])
@pytest.mark.parametrize("same_chunk", [True, False], ids=["in the last chunk", "in a later chunk"])
def test_bytes_after_the_stream_are_refused(format_version: int, after: bytes, same_chunk: bool) -> None:
    stream = stream_for(format_version)
    extra = after if after == b"\x00" else stream
    decoder = object_decoder(format_version)

    with pytest.raises(UnreadableIndexObject):
        if same_chunk:
            list(decoder.decode(stream + extra))
        else:
            list(decoder.decode(stream))
            assert decoder.finished
            list(decoder.decode(extra))


@pytest.mark.parametrize("format_version", [3, 4])
def test_a_stream_whose_own_check_does_not_match_is_refused(format_version: int) -> None:
    """Gzip's CRC-32, 8 bytes from the end, and zstd's checksum, the last 4: what is left on the function
    to check the decompressed bytes with, since it no longer hashes them."""
    stream = bytearray(stream_for(format_version))
    stream[-8 if format_version == 3 else -4] ^= 0x01
    with pytest.raises(UnreadableIndexObject):
        decoded(format_version, bytes(stream), 65_536)


@pytest.mark.parametrize(("format_version", "stream_of"), [(3, 4), (4, 3)])
def test_a_stream_of_the_other_compression_is_refused(format_version: int, stream_of: int) -> None:
    with pytest.raises(UnreadableIndexObject):
        decoded(format_version, stream_for(stream_of), 65_536)


def test_the_writer_gives_one_checksummed_frame_that_records_its_size(tmp_path: Path) -> None:
    source, target = tmp_path / "file.sqlite", tmp_path / "file.sqlite.zst"
    source.write_bytes(CONTENT)

    SqliteSearchIndexWriter().compress(source, target)

    compressed = target.read_bytes()
    frame = zstd.get_frame_info(compressed)
    assert compressed[:4] == b"\x28\xb5\x2f\xfd"
    assert compressed[4] & 0b100, "the descriptor's checksum bit"
    assert frame.decompressed_size == len(CONTENT)
    assert zstd.get_frame_size(compressed) == len(compressed), "one frame, and nothing after it"
    assert zstd.decompress(compressed) == CONTENT
    assert ZSTD_LEVEL == 9
    level_nine = zstd.ZstdCompressor(options=LEVEL_NINE_THREADED)
    level_nine.set_pledged_input_size(len(CONTENT))
    assert compressed == level_nine.compress(CONTENT) + level_nine.flush(), "the level the manifest records"


def test_the_same_file_gives_the_same_object_however_many_cores_compress_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The cloud run has two vCPUs and the operator's Mac more, and both write the same index."""
    source = tmp_path / "file.sqlite"
    source.write_bytes(CONTENT * 4)
    written: set[bytes] = set()
    for cores in (1, 2, 8, 64, None):
        monkeypatch.setattr(os, "cpu_count", lambda cores=cores: cores)
        target = tmp_path / f"{cores}.zst"
        SqliteSearchIndexWriter().compress(source, target)
        written.add(target.read_bytes())
    assert len(written) == 1
