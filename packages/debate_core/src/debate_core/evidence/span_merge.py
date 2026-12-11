"""Joining markup spans of one style that overlap or touch (v1-e09-t10).

In v1-e09-t09's rounds the most common reason for a `card.markup` repair was two underline spans
that shared characters. The guard (:func:`~debate_core.evidence.selection_guard.markup_problems`,
``overlapping_same_style``) refuses them, and on two cards the repair answer overlapped again, so
the card was refused. Two spans of one style in one paragraph that overlap mark exactly the
characters their union marks, so joining them changes nothing the debater sees and needs no model.
:func:`merge_same_style_spans` joins them, and nothing more.

**Joined.** Two spans are joined when they name the same paragraph and the same style, and share a
character or touch: one ends exactly where the other starts. Joining is transitive, so a chain of
such spans becomes one span. The joined span runs from the earliest start to the latest end of the
spans it joins: exactly their union, never wider, since touching and overlapping spans leave no gap.

**Never joined.** Spans of different styles are never merged or moved: an underline and a highlight
that overlap are both kept exactly as given, so a highlight the underline does not cover is still
the guard's to refuse. Spans in different paragraphs are never merged. A span that ends at or before
where it starts joins nothing and is left for the guard to refuse.

**Purpose.** A joined span keeps the purpose its spans all agree on, and is null when they disagree,
a null purpose counting as a different one.

**Order.** A joined span takes the place of the first span it joins, in the answer's order; every
other span keeps its place. An answer with nothing to join is returned as it is, the same object.

**Offsets only** (ADR-0006). The merge reads paragraph numbers, offsets, styles and purposes, never
the snapshot's text, and the answer's rationale is kept as written. The evidence is still sliced
from the snapshot at the offsets and verified.
"""

from __future__ import annotations

from collections import defaultdict

from debate_core.domain import SpanPurpose, SpanStyle
from debate_core.evidence.selection_contract import MarkupSpan, MarkupSuggestion

__all__ = ["merge_same_style_spans"]


def _groups(spans: tuple[MarkupSpan, ...]) -> list[list[int]]:
    """The indices of `spans` that join, one list per joined span, each holding at least two."""
    by_paragraph_and_style: defaultdict[tuple[int, SpanStyle], list[int]] = defaultdict(list)
    for index, span in enumerate(spans):
        if span.start_offset < span.end_offset:
            by_paragraph_and_style[(span.paragraph, span.style)].append(index)
    groups: list[list[int]] = []
    for indices in by_paragraph_and_style.values():
        current: list[int] = []
        current_end = 0
        for index in sorted(indices, key=lambda i: (spans[i].start_offset, spans[i].end_offset, i)):
            span = spans[index]
            if current and span.start_offset <= current_end:
                current.append(index)
                current_end = max(current_end, span.end_offset)
                continue
            if len(current) > 1:
                groups.append(current)
            current, current_end = [index], span.end_offset
        if len(current) > 1:
            groups.append(current)
    return groups


def _joined(members: list[MarkupSpan]) -> MarkupSpan:
    purposes: set[SpanPurpose | None] = {member.purpose for member in members}
    first = members[0]
    return first.evolve(
        start_offset=min(member.start_offset for member in members),
        end_offset=max(member.end_offset for member in members),
        purpose=purposes.pop() if len(purposes) == 1 else None,
    )


def merge_same_style_spans(markup: MarkupSuggestion) -> MarkupSuggestion:
    """`markup` with every overlapping or touching pair of same-style spans in a paragraph joined.

    Returns `markup` itself when no two spans join.
    """
    groups = _groups(markup.spans)
    if not groups:
        return markup
    replaced: dict[int, MarkupSpan] = {}
    dropped: set[int] = set()
    for group in groups:
        ordered = sorted(group)
        replaced[ordered[0]] = _joined([markup.spans[index] for index in ordered])
        dropped.update(ordered[1:])
    spans = tuple(
        replaced.get(index, span) for index, span in enumerate(markup.spans) if index not in dropped
    )
    return markup.evolve(spans=spans)
