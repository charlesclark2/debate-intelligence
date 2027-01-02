"""The roles a model chose for cards, as a file under `<data_dir>/landscape/` (`v1-e32-t76`).

The filesystem implementation of :class:`~debate_core.application.ports.card_role_store.CardRoleStore`::

    <data_dir>/landscape/card_roles/<caselist>.jsonl    one card's role per line

(:mod:`debate_core.integrations.landscape.saved_answers`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from debate_core.domain.landscape_card_roles import SavedRole
from debate_core.integrations.landscape.saved_answers import SavedAnswerFiles

__all__ = ["CARD_ROLES_DIRECTORY", "LocalCardRoleStore"]

CARD_ROLES_DIRECTORY: Final = "card_roles"


class LocalCardRoleStore(SavedAnswerFiles[SavedRole]):
    """The saved-role files of one data directory."""

    def __init__(self, data_dir: Path) -> None:
        super().__init__(data_dir, CARD_ROLES_DIRECTORY, SavedRole, role="the saved roles of cards")
