"""Measuring `card.select`'s cuts on their own, before any markup is paid for (v1-e09-t19).

`scripts/run_card_span_eval.py --cuts-only`, given no second step, cuts each card with the production
`CardSelector` and stops there: `card.markup` is never asked. `worked_examples_rule.py` reads its reports.

Each row counts the cut against the coach's marks in scored characters, with the same
:func:`~tests.evals.card_spans.metrics.count_case` as an ordinary report. A card whose end the coach has
since ruled on (:data:`~tests.evals.card_spans.worked_examples_rule.RULED_ENDS`) is counted a second time
against that end. A report holds counts, versions, routes and costs: never a tag, an offset, the paragraphs
of a cut, a URL or any text.

A selection refused after its repair is a row that is `refused` and scores nothing, as in an ordinary
report. Nothing here, or in the selector, refuses or shortens a cut for its length.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.corpus import CardGroup, load_text
from tests.evals.card_spans.metrics import CoachMarks, ModelMarks, Range, count_case
from tests.evals.card_spans.report import shortened_in_a_row
from tests.evals.card_spans.runner import (
    CallRecord,
    CountingRouter,
    PromptVersions,
    cost_of,
    known_sum,
    snapshot_in_memory,
)
from tests.evals.card_spans.second_look import CUT_COUNTS, cuts_report, one_unbroken_passage
from tests.evals.card_spans.worked_examples_rule import RULED_ENDS, SELECT_CUTS_FORMAT

from debate_core.application.card_selection import CardSelector
from debate_core.application.errors import InvalidModelOutput
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.structured_output import REPAIR_PROMPT_ID, StructuredOutputGuard
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.usage import ModelPricing
from debate_core.testing.fakes.clock_and_ids import SequentialIdGenerator

__all__ = ["run_select_cuts", "select_cuts_report", "summary"]

A_WORD: Final = re.compile(r"\S+")


def ending_at(coach: CoachMarks, end: int) -> CoachMarks:
    """`coach`'s marks with everything from `end` on left out."""

    def kept(ranges: Sequence[Range]) -> tuple[Range, ...]:
        return tuple((start, min(stop, end)) for start, stop in ranges if start < end)

    return CoachMarks(kept(coach.segments), kept(coach.underline), kept(coach.highlight))


def _counted(text: str, coach: CoachMarks, cut: Range | None) -> dict[str, int]:
    """The cut's words, how many start outside the coach's card, and its counts; `None` is a refused cut."""
    counts = count_case(text, coach, None if cut is None else ModelMarks((cut,), (), (), ""))
    starts = [] if cut is None else [one.start() for one in A_WORD.finditer(text, *cut)]
    outside = sum(1 for at in starts if not any(start <= at < end for start, end in coach.segments))
    return {
        "words": len(starts),
        "words_outside": outside,
        **{name: getattr(counts, name) for name in CUT_COUNTS},
    }


async def _cut(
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
    shortens_explanations: bool,
) -> dict[str, Any]:
    case = group.first
    text = load_text(case, snapshot_folder)
    snapshot, _, service = await snapshot_in_memory(
        case, number, snapshot_folder / case.case_id, SequentialIdGenerator("CARD", start=number * 1000)
    )
    selector = CardSelector(
        StructuredOutputGuard(router, registry, repair_prompt_version=versions.repair),
        select_version=versions.select,
        shortens_explanations=shortens_explanations,
    )
    first_call, numbered = len(router.calls), NumberedSnapshot(text)
    cut: Range | None = None
    one_passage = False
    shortened = 0
    try:
        selected = await selector.select(await service.load(snapshot), case.research_need, card_type)
    except InvalidModelOutput:
        pass
    else:
        passages = [numbered.passage_range(passage) for passage in selected.selection.passages]
        cut = passages[0][0], passages[-1][1]
        shortened = int(selected.rationale_shortened_from is not None)
        one_passage = one_unbroken_passage(selected.selection, router.selections[-1], numbered)
    calls = router.calls[first_call:]
    ruled_end = RULED_ENDS.get(case.case_id)
    at_the_ruled_end = (
        {}
        if ruled_end is None
        else {
            "at_the_ruled_end": _counted(
                text.text, ending_at(case.coach, numbered.paragraph(ruled_end).end), cut
            )
        }
    )
    return {
        "case_ids": list(group.case_ids),
        "event": case.event,
        "source_type": case.source_type,
        "split": split,
        "refused": cut is None,
        "cut": _counted(text.text, case.coach, cut),
        **at_the_ruled_end,
        "one_passage": one_passage,
        "calls": len(calls),
        "repairs": sum(1 for call in calls if call.prompt_id == REPAIR_PROMPT_ID),
        "input_tokens": known_sum([call.input_tokens for call in calls]),
        "output_tokens": known_sum([call.output_tokens for call in calls]),
        "cost_usd": cost_of(calls, pricing),
        **shortened_in_a_row(shortened),
    }


async def run_select_cuts(
    groups: Sequence[CardGroup],
    splits: Mapping[str, str],
    *,
    router: ModelRouter,
    registry: PromptRegistry,
    snapshot_folder: Path,
    pricing: ModelPricing | None,
    versions: PromptVersions,
    card_types: Mapping[tuple[str, ...], CardType] | None = None,
    shortens_explanations: bool = True,
) -> tuple[list[dict[str, Any]], list[CallRecord]]:
    """Cut every card in `groups`, one at a time: the report's rows, and every call made."""
    for group in groups:
        load_text(group.first, snapshot_folder)
    counting = CountingRouter(router)
    rows = [
        await _cut(
            group,
            number,
            splits[group.first.case_id],
            router=counting,
            registry=registry,
            snapshot_folder=snapshot_folder,
            pricing=pricing,
            versions=versions,
            card_type=(card_types or {}).get(group.case_ids),
            shortens_explanations=shortens_explanations,
        )
        for number, group in enumerate(groups, start=1)
    ]
    return rows, counting.calls


def select_cuts_report(
    rows: Sequence[Mapping[str, Any]], run: Mapping[str, Any], **made: Any
) -> dict[str, Any]:
    """The report `worked_examples_rule.py` reads, in a format no rule for a second step takes."""
    return {**cuts_report(rows, run, **made), "format": SELECT_CUTS_FORMAT}


def summary(stem: str, report: Mapping[str, Any]) -> str:
    """The one line an operator pastes back: counts and the cost."""
    totals, cards = report["totals"], report["cards"]
    broken = sum(1 for card in cards if not card["refused"] and not card["one_passage"])
    cost = "unknown" if totals["cost_usd"] is None else f"${totals['cost_usd']:.4f}"
    return (
        f"{stem}: {totals['cards']} cards cut, {sum(1 for card in cards if card['refused'])} refused, "
        f"{broken} not one unbroken passage; {totals['calls']} calls, {totals['repairs']} repairs; "
        f"the cuts cost {cost}"
    )
