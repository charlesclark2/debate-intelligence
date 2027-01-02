"""A caselist's file of saved model answers under `<data_dir>/landscape/`, one JSON object per line.

What the saved summaries of positions (`v1-e32-t70`) and the saved roles of cards (`v1-e32-t76`) share::

    <data_dir>/landscape/<directory>/<caselist>.jsonl

It is written to `<caselist>.jsonl.incoming` beside it and renamed over it. The other landscape caches use a
temporary file with a random name (:func:`~debate_core.integrations.file_streaming.atomic_replacement`),
which a killed write leaves behind under a name nothing knows. What is here is what a removal must delete, so
its temporary name is fixed: the next write replaces it, and the removal's block deletes it.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from debate_core.domain.base import DomainModel
from debate_core.integrations.landscape.classification_store import LANDSCAPE_DIRECTORY
from debate_core.integrations.local.refusals import refused_as_access_denied

__all__ = ["SavedAnswerFiles"]


class SavedAnswerFiles[AnswerT: DomainModel]:
    """The files of one kind of answer in one data directory. `role` names them in a refusal."""

    def __init__(self, data_dir: Path, directory: str, model: type[AnswerT], *, role: str) -> None:
        self._root = data_dir / LANDSCAPE_DIRECTORY / directory
        self._model = model
        self._role = role

    def path(self, caselist: str) -> Path:
        return self._root / f"{caselist}.jsonl"

    async def read(self, caselist: str) -> tuple[AnswerT, ...]:
        path = self.path(caselist)
        entries: list[AnswerT] = []
        with refused_as_access_denied("read", self._role):
            if not path.is_file():
                return ()
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    entries.append(self._model.model_validate_json(line))
                except ValidationError:
                    # Prints nothing and is asked about again, rather than stop the report.
                    continue
        return tuple(entries)

    async def replace(self, caselist: str, entries: Sequence[AnswerT]) -> None:
        lines = sorted(
            json.dumps(one.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            for one in entries
        )
        path = self.path(caselist)
        incoming = path.with_name(f"{path.name}.incoming")
        with refused_as_access_denied("write", self._role):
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
