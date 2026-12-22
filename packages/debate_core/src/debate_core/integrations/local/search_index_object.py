"""The published search index's compressed object: written as zstd, read as zstd or gzip (`v1-e39-t33`).

Since format 5 (`v1-e39-t35`) the same library compresses one row's text or formatting at a time,
inside the index: :func:`compress_row` as the writer stores it, :func:`decompress_row` as the reader
reads it.

The one module that names a compression library for it. :func:`compress_object` is what
:class:`~debate_core.integrations.local.search_index.SqliteSearchIndexWriter` compresses a built index
with, and :func:`object_decoder` is the :data:`~debate_core.application.ports.search_index_object.
ObjectDecoderFactory` the composition roots wire.

`backports.zstd` is later Pythons' own `compression.zstd`, packaged for the one this runs on. It comes
with `debate-core`'s `tub` extra.

## The same file gives the same object

The frame is written at level 9 with its content size and checksum, in zstd's multi-threaded mode, whose
output does not depend on how many threads there are: the cloud run's two vCPUs and the operator's Mac
write the same bytes. One thread without that mode would write others, so it is always asked for.
"""

from __future__ import annotations

import os
import zlib
from collections.abc import Iterator
from pathlib import Path
from typing import Final

from backports import zstd

from debate_core.application.ports.search_index_object import SearchIndexObjectDecoder, UnreadableIndexObject
from debate_core.domain.search_index import ZSTD_OBJECT_FORMAT_VERSION

__all__ = [
    "ZSTD_LEVEL",
    "GzipObjectDecoder",
    "ZstdObjectDecoder",
    "compress_object",
    "compress_row",
    "decompress_row",
    "object_decoder",
]

ZSTD_LEVEL: Final = 9
"""ADR-0019 (c) 2, by the PM's ruling Q2 of 2026-12-19."""

_MAX_WORKERS: Final = 8
"""Each compressing thread holds its own buffers: at 8, half a gibibyte on an index of 1.35 GB."""

_PIECE: Final = 1024 * 1024
"""The most one step decompresses to, so a small object that grows without end is met a piece at a time."""


def compress_object(source: Path, destination: Path) -> None:
    """Write `source` to `destination`, which must not exist yet, as one zstd frame."""
    compressor = zstd.ZstdCompressor(
        options={
            zstd.CompressionParameter.compression_level: ZSTD_LEVEL,
            zstd.CompressionParameter.checksum_flag: 1,
            zstd.CompressionParameter.nb_workers: min(_MAX_WORKERS, os.cpu_count() or 1),
        }
    )
    with source.open("rb") as raw, destination.open("xb") as out:
        compressor.set_pledged_input_size(os.fstat(raw.fileno()).st_size)
        for chunk in iter(lambda: raw.read(_PIECE), b""):
            out.write(compressor.compress(chunk))
        out.write(compressor.flush())


class GzipObjectDecoder:
    """One gzip member, by the standard library's zlib: formats 1 to 3. Zlib checks its CRC-32."""

    def __init__(self) -> None:
        self._inflater = zlib.decompressobj(wbits=16 + zlib.MAX_WBITS)

    @property
    def finished(self) -> bool:
        return self._inflater.eof

    def decode(self, chunk: bytes) -> Iterator[bytes]:
        pending = chunk
        while pending:
            if self._inflater.eof:
                raise UnreadableIndexObject("bytes follow the gzip stream")
            try:
                piece = self._inflater.decompress(pending, _PIECE)
            except zlib.error:
                raise UnreadableIndexObject("the gzip stream is damaged") from None
            yield piece
            pending = self._inflater.unconsumed_tail or self._inflater.unused_data


class ZstdObjectDecoder:
    """One zstd frame: format 4. The library checks the checksum :func:`compress_object` asks for."""

    def __init__(self) -> None:
        self._decompressor = zstd.ZstdDecompressor()

    @property
    def finished(self) -> bool:
        return self._decompressor.eof

    def decode(self, chunk: bytes) -> Iterator[bytes]:
        pending = chunk
        while pending or not (self._decompressor.eof or self._decompressor.needs_input):
            if self._decompressor.eof:
                raise UnreadableIndexObject("bytes follow the zstd frame")
            try:
                piece = self._decompressor.decompress(pending, _PIECE)
            except zstd.ZstdError:
                raise UnreadableIndexObject("the zstd frame is damaged") from None
            if piece:
                yield piece
            # The decompressor keeps what it has not used; after the frame's end it hands it back.
            pending = self._decompressor.unused_data if self._decompressor.eof else b""


def object_decoder(format_version: int) -> SearchIndexObjectDecoder:
    """A new decoder for an object of an index of `format_version`."""
    return ZstdObjectDecoder() if format_version >= ZSTD_OBJECT_FORMAT_VERSION else GzipObjectDecoder()


def compress_row(value: str) -> bytes:
    """One row's text, UTF-8, as one zstd frame at :data:`ZSTD_LEVEL` with its content size and no
    checksum: the object's checksum covers every row of the file it holds."""
    return zstd.compress(value.encode("utf-8"), level=ZSTD_LEVEL)


def decompress_row(stored: bytes) -> str:
    """The text :func:`compress_row` stored. `ValueError` for bytes it did not write."""
    if not isinstance(stored, bytes):
        raise ValueError("a compressed row is bytes")
    try:
        return zstd.decompress(stored).decode("utf-8")
    except (zstd.ZstdError, UnicodeDecodeError):
        raise ValueError("a compressed row is not one zstd frame of UTF-8 text") from None
