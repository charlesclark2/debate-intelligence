"""The published search index's compressed object, read (`v1-e39-t33`).

:func:`object_decoder` is the :data:`~debate_core.application.ports.search_index_object.
ObjectDecoderFactory` the composition roots wire.
"""

from __future__ import annotations

import zlib
from collections.abc import Iterator
from typing import Final

from debate_core.application.ports.search_index_object import SearchIndexObjectDecoder, UnreadableIndexObject

__all__ = ["ZSTD_LEVEL", "GzipObjectDecoder", "object_decoder"]

ZSTD_LEVEL: Final = 9

_PIECE: Final = 1024 * 1024
"""The most one step decompresses to, so a small object that grows without end is met a piece at a time."""


class GzipObjectDecoder:
    """One gzip member, by the standard library's zlib."""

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


def object_decoder(format_version: int) -> SearchIndexObjectDecoder:
    """A new decoder for an object of an index of `format_version`."""
    return GzipObjectDecoder()
