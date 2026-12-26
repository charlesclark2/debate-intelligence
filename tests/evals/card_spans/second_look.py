"""Measuring a second look at each cut on its own, before any markup is paid for (v1-e09-t46).

The PM's ruling of 2026-12-25: `card.extend` is recorded alone, on the baseline's own cuts, and only an arm
whose cuts meet the conditions (`second_look_rule.py`) is marked up. So this run cuts each card with the
production `CardSelector` given an `extend_version`, and stops there: `card.markup` is never asked.

A cuts report gives each card its two cuts, the first and the lengthened, counted against the coach's marks
in scored characters by the same :func:`~tests.evals.card_spans.metrics.count_case` as an ordinary report. It
holds counts, versions, the routes and the cost of the look: never a tag, an offset, a paragraph's number, a
URL or any text.

:func:`one_unbroken_passage` checks each cut apart from the code that lengthened it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.corpus import CardGroup, load_text
from tests.evals.card_spans.metrics import ModelMarks, count_case
from tests.evals.card_spans.runner import (
    CallRecord,
    CountingRouter,
    PromptVersions,
    cost_of,
    known_sum,
    snapshot_in_memory,
)
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT

from debate_core.application.card_selection import CardSelector
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.structured_output import REPAIR_PROMPT_ID, StructuredOutputGuard
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CARD_EXTEND_PROMPT_ID, CardSelection, SelectedPassage
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.usage import ModelPricing
from debate_core.testing.fakes.clock_and_ids import SequentialIdGenerator

__all__ = ["CUT_COUNTS", "cuts_report", "one_unbroken_passage", "run_second_looks"]

CUT_COUNTS: Final = (
    "selection_both",
    "selection_model",
    "selection_coach",
    "underline_coach",
    "underline_coach_in_selection",
)
"""What a cut has before it is marked up, by :class:`~tests.evals.card_spans.metrics.CaseCounts`' names."""


def one_unbroken_passage(final: CardSelection, answered: CardSelection, numbered: NumberedSnapshot) -> bool:
    """Whether `final` is one passage of whole paragraphs that holds all `answered` holds.

    `answered` is what `card.select` said, before the selector joined or moved anything, so nothing the
    selector or the second look did is taken on trust."""
    if len(final.passages) != 1:
        return False
    start, end = numbered.passage_range(final.passages[0])
    paragraphs = [numbered.paragraph(number) for number in range(1, numbered.paragraph_count + 1)]
    whole = start in {one.start for one in paragraphs} and end in {one.end for one in paragraphs}
    held = [numbered.passage_range(passage) for passage in answered.passages]
    return whole and start <= min(first for first, _ in held) and end >= max(last for _, last in held)


def _counted(text: str, coach: Any, numbered: NumberedSnapshot, cut: SelectedPassage) -> dict[str, int]:
    start, end = numbered.passage_range(cut)
    counts = count_case(text, coach, ModelMarks(((start, end),), (), (), ""))
    return {"words": len(text[start:end].split()), **{name: getattr(counts, name) for name in CUT_COUNTS}}


async def _look(
    group: CardGroup,
    number: int,
    split: str,
    *,
    router: CountingRouter,
    registry: PromptRegistry,
    snapshot_folder: Path,
    pricing: ModelPricing | None,
    versions: PromptVersions,
    card_type: CardType | None,
) -> dict[str, Any]:
    case = group.first
    text = load_text(case, snapshot_folder)
    snapshot, _, service = await snapshot_in_memory(
        case, number, snapshot_folder / case.case_id, SequentialIdGenerator("CARD", start=number * 1000)
    )
    selector = CardSelector(
        StructuredOutputGuard(router, registry, repair_prompt_version=versions.repair),
        select_version=versions.select,
        extend_version=versions.extend,
    )
    first_call = len(router.calls)
    selected = await selector.select(await service.load(snapshot), case.research_need, card_type)
    look = selected.second_look
    assert look is not None, "a cuts report is of second looks"
    calls = [
        call for call in router.calls[first_call:] if CARD_EXTEND_PROMPT_ID in (call.prompt_id, call.repaired)
    ]
    numbered = NumberedSnapshot(text)
    cut = selected.selection.passages[0]
    first = SelectedPassage(first_paragraph=look.first_paragraph, last_paragraph=look.last_paragraph)
    return {
        "case_ids": list(group.case_ids),
        "event": case.event,
        "source_type": case.source_type,
        "split": split,
        "first_cut": _counted(text.text, case.coach, numbered, first),
        "cut": _counted(text.text, case.coach, numbered, cut),
        "paragraphs_before": look.first_paragraph - cut.first_paragraph,
        "paragraphs_after": cut.last_paragraph - look.last_paragraph,
        "usable": look.metadata is not None,
        "one_passage": one_unbroken_passage(selected.selection, router.selections[-1], numbered),
        "calls": len(calls),
        "repairs": sum(1 for call in calls if call.prompt_id == REPAIR_PROMPT_ID),
        "input_tokens": known_sum([call.input_tokens for call in calls]),
        "output_tokens": known_sum([call.output_tokens for call in calls]),
        "cost_usd": cost_of(calls, pricing),
    }


async def run_second_looks(
    groups: Sequence[CardGroup],
    splits: Mapping[str, str],
    *,
    router: ModelRouter,
    registry: PromptRegistry,
    snapshot_folder: Path,
    pricing: ModelPricing | None,
    versions: PromptVersions,
    card_types: Mapping[tuple[str, ...], CardType] | None = None,
) -> tuple[list[dict[str, Any]], list[CallRecord]]:
    """Cut every card in `groups` and look again at each cut, one card at a time; the report's rows, and
    every call made. Raises as :func:`~tests.evals.card_spans.runner.run_groups` does."""
    for group in groups:
        load_text(group.first, snapshot_folder)
    counting = CountingRouter(router)
    rows = [
        await _look(
            group,
            number,
            splits[group.first.case_id],
            router=counting,
            registry=registry,
            snapshot_folder=snapshot_folder,
            pricing=pricing,
            versions=versions,
            card_type=(card_types or {}).get(group.case_ids),
        )
        for number, group in enumerate(groups, start=1)
    ]
    return rows, counting.calls


def cuts_report(rows: Sequence[Mapping[str, Any]], run: Mapping[str, Any], **made: Any) -> dict[str, Any]:
    """The report `second_look_rule.py` reads. `made` is how: the prompts, routes and models."""

    def total(name: str) -> Any:
        return known_sum([row[name] for row in rows])

    return {
        "format": CUTS_FORMAT,
        "run": dict(run),
        **made,
        "totals": {
            "cards": len(rows),
            **{
                name: total(name)
                for name in ("calls", "repairs", "input_tokens", "output_tokens", "cost_usd")
            },
        },
        "cards": [dict(row) for row in rows],
    }
