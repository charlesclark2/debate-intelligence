"""The port a published search index's compressed object is read through (`v1-e39-t33`).

The pilot's index is published as one compressed object (ADR-0019 (c) 2). Two use cases decompress it:
:class:`~debate_core.application.search_index_holder.SearchIndexHolder`, which streams it into the
function's `/tmp`, and :class:`~debate_core.application.search_index_publish.SearchIndexPublishService`,
which checks it before anything is uploaded. Which compression it is follows from the index's format
version, and :mod:`debate_core.integrations.local.search_index_object` holds the libraries.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Protocol, runtime_checkable

__all__ = [
    "ObjectDecoderFactory",
    "SearchIndexObjectDecoder",
    "UnreadableIndexObject",
]


class UnreadableIndexObject(Exception):
    """The bytes are not one whole compressed stream: damaged, or followed by other bytes."""


@runtime_checkable
class SearchIndexObjectDecoder(Protocol):
    """Decompresses one object, fed in order, never holding more than a piece of it."""

    @property
    def finished(self) -> bool:
        """Whether the stream has ended. An object cut short leaves this `False`."""
        ...

    def decode(self, chunk: bytes) -> Iterator[bytes]:
        """What `chunk` decompresses to, in pieces of at most a mebibyte, each made as it is asked for.

        Raises :class:`UnreadableIndexObject` for damaged bytes, and for bytes after the stream's end.
        """
        ...


ObjectDecoderFactory = Callable[[int], SearchIndexObjectDecoder]
"""A new decoder for an object of an index of this format version."""
