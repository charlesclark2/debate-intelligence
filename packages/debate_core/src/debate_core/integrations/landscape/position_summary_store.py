"""The saved summaries of positions, as a file under `<data_dir>/landscape/` (`v1-e32-t70`).

The filesystem implementation of :class:`~debate_core.application.ports.position_summary_store.
PositionSummaryStore`::

    <data_dir>/landscape/position_summaries/<caselist>.jsonl    one position's summary per line

It is written to `<caselist>.jsonl.incoming` beside it and renamed over it. The other landscape caches use a
temporary file with a random name (:func:`~debate_core.integrations.file_streaming.atomic_replacement`),
which a killed write leaves behind under a name nothing knows. This file holds sentences a removal must
delete, so its temporary name is fixed: the next write replaces it, and the removal's block deletes it.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from pydantic import ValidationError

from debate_core.domain.landscape_summaries import SavedSummary
from debate_core.integrations.landscape.classification_store import LANDSCAPE_DIRECTORY
from debate_core.integrations.local.refusals import refused_as_access_denied

__all__ = ["POSITION_SUMMARIES_DIRECTORY", "LocalPositionSummaryStore"]

POSITION_SUMMARIES_DIRECTORY: Final = "position_summaries"
_ROLE: Final = "the saved summaries of positions"


class LocalPositionSummaryStore:
    """The saved-summary files of one data directory."""

    def __init__(self, data_dir: Path) -> None:
        self._root = data_dir / LANDSCAPE_DIRECTORY / POSITION_SUMMARIES_DIRECTORY

    def path(self, caselist: str) -> Path:
        return self._root / f"{caselist}.jsonl"

    async def read(self, caselist: str) -> tuple[SavedSummary, ...]:
        path = self.path(caselist)
        entries: list[SavedSummary] = []
        with refused_as_access_denied("read", _ROLE):
            if not path.is_file():
                return ()
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    entries.append(SavedSummary.model_validate_json(line))
                except ValidationError:
                    # Prints nothing and is asked about again, rather than stop the report.
                    continue
        return tuple(entries)

    async def replace(self, caselist: str, entries: Sequence[SavedSummary]) -> None:
        lines = sorted(
            json.dumps(one.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            for one in entries
        )
        path = self.path(caselist)
        incoming = path.with_name(f"{path.name}.incoming")
        with refused_as_access_denied("write", _ROLE):
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with incoming.open("w", encoding="utf-8") as stream:
                    stream.write("".join(f"{line}\n" for line in lines))
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(incoming, path)
            except BaseException:
                incoming.unlink(missing_ok=True)
                raise
