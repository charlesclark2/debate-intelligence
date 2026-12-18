"""Skeleton for the red run."""

from __future__ import annotations

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection

__all__ = ["cut_partway_through_a_paragraph", "widen_to_paragraph_edges"]


def cut_partway_through_a_paragraph(selection: CardSelection, numbered: NumberedSnapshot) -> bool:
    return False


def widen_to_paragraph_edges(selection: CardSelection, numbered: NumberedSnapshot) -> CardSelection:
    return selection
