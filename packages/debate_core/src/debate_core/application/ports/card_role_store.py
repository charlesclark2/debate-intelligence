"""Where the roles a model chose for a caselist's cards are kept on this machine (`v1-e32-t76`).

One file per caselist, written whole, so a removal deletes it whole. It holds digests of what was sent, never
a tag.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from debate_core.domain.landscape_card_roles import SavedRole

__all__ = ["CardRoleStore"]


@runtime_checkable
class CardRoleStore(Protocol):
    async def read(self, caselist: str) -> tuple[SavedRole, ...]:
        """What is saved for `caselist`; none when nothing is. A line it cannot read is not there."""
        ...

    async def replace(self, caselist: str, entries: Sequence[SavedRole]) -> None:
        """Keep exactly `entries` for `caselist`, whole or not at all."""
        ...
