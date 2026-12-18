"""The name of the marker at the root of every restored copy, in a module that imports nothing (`v1-e40-t23`).

:mod:`~debate_core.application.caselist.run_state_restore` writes it (`v1-e40-t21`), and
:mod:`~debate_core.application.landscape_restored_copy` requires it of a report's `--restored-copy`.
The second is imported by :mod:`~debate_core.application.caselist_sync`, which the first imports in
turn, so the name lives here, where both can import it.
"""

from __future__ import annotations

from typing import Final

__all__ = ["RESTORED_COPY_MARKER"]

RESTORED_COPY_MARKER: Final = "debate-research-restored-copy.json"
"""The file at the root of every copy a restore makes, saying the directory is a restored copy (`v1-e40-t21`).

No file of a data directory is named after the tool, so the name cannot collide with one. The annual
purge's step 1 and the landscape runbook's last step find leftover copies by it, at any depth, and
`landscape report --restored-copy` refuses a directory without it (`v1-e40-t23`).
"""
