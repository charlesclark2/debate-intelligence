"""The saved summaries of positions, as a file under `<data_dir>/landscape/` (`v1-e32-t70`).

The filesystem implementation of :class:`~debate_core.application.ports.position_summary_store.
PositionSummaryStore`::

    <data_dir>/landscape/position_summaries/<caselist>.jsonl    one position's summary per line

This file holds sentences a removal must delete (:mod:`debate_core.integrations.landscape.saved_answers`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from debate_core.domain.landscape_summaries import SavedSummary
from debate_core.integrations.landscape.saved_answers import SavedAnswerFiles

__all__ = ["POSITION_SUMMARIES_DIRECTORY", "LocalPositionSummaryStore"]

POSITION_SUMMARIES_DIRECTORY: Final = "position_summaries"


class LocalPositionSummaryStore(SavedAnswerFiles[SavedSummary]):
    """The saved-summary files of one data directory."""

    def __init__(self, data_dir: Path) -> None:
        super().__init__(
            data_dir, POSITION_SUMMARIES_DIRECTORY, SavedSummary, role="the saved summaries of positions"
        )
