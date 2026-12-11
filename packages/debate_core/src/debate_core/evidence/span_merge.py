"""Joining markup spans of one style that overlap or touch (v1-e09-t10). SKELETON: joins nothing."""

from __future__ import annotations

from debate_core.evidence.selection_contract import MarkupSuggestion

__all__ = ["merge_same_style_spans"]


def merge_same_style_spans(markup: MarkupSuggestion) -> MarkupSuggestion:
    """Skeleton for the red run: returns the answer as given."""
    return markup
