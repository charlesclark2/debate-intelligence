"""Where the summaries a model wrote of a caselist's positions are kept on this machine (`v1-e32-t70`).

One file per caselist, written whole, so a removal deletes it whole: it holds digests of the inputs, never
their text, and nobody could search it for a removed school's words.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from debate_core.domain.landscape_summaries import SavedSummary

__all__ = ["PositionSummaryStore"]


@runtime_checkable
class PositionSummaryStore(Protocol):
    async def read(self, caselist: str) -> tuple[SavedSummary, ...]:
        """What is saved for `caselist`; none when nothing is. A line it cannot read is not there."""
        ...

    async def replace(self, caselist: str, entries: Sequence[SavedSummary]) -> None:
        """Keep exactly `entries` for `caselist`, whole or not at all."""
        ...
