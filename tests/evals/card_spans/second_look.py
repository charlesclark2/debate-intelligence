"""Measuring a second look at each cut, or a trim of it, before any markup is paid for (v1-e09-t46, t56).

The PM's ruling of 2026-12-25: `card.extend` is recorded alone, on the baseline's own cuts, and only an arm
whose cuts meet the conditions (`second_look_rule.py`) is marked up. So this run cuts each card with the
production `CardSelector` given an `extend_version`, and stops there: `card.markup` is never asked.

A cuts report gives each card its two cuts, the first and the lengthened, counted against the coach's marks
in scored characters by the same :func:`~tests.evals.card_spans.metrics.count_case` as an ordinary report. It
holds counts, versions, the routes and the cost of the look: never a tag, an offset, a paragraph's number, a
URL or any text.

:func:`one_unbroken_passage` checks each cut apart from the code that lengthened it.

**A trim** (`card.trim`, v1-e09-t56) is measured the same way, by a run given a `trim_version` instead. Its
report has every card too: one whose cut was one passage is not `asked`, and keeps its cut. Paragraphs taken
off an end are counted below zero, and :func:`one_run_inside` is the check.

**A look that labels what it passes** (`card.extend` 2.0.0 on, v1-e09-t56) is given only to a cut of one
passage, so its report says which cards were `asked`, and why its labels and not its numbers set an end of
the card, one kind for each such end (`overruled`, by `OverruledNumber`'s names). A card in :data:`NEW_ENDS`
is also counted against the coach's later ruling on where it ends, which no score reads.

**The coach's own cuts.** Such a look can be given each card cut exactly where the coach cut it, in place of
`card.select`'s cut (`from_the_coachs_cuts`). Every one is right already, so what it changes is harm.
"""

from __future__ import annotations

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
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT

from debate_core.application.card_selection import CardSelector, labels_what_it_passes
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.structured_output import REPAIR_PROMPT_ID, StructuredOutputGuard
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import (
    CARD_EXTEND_PROMPT_ID,
    CARD_TRIM_PROMPT_ID,
    CardSelection,
    SecondLook,
    SelectedPassage,
)
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.usage import ModelPricing
from debate_core.testing.fakes.clock_and_ids import SequentialIdGenerator

__all__ = [
    "CUT_COUNTS",
    "NEW_ENDS",
    "cuts_report",
    "one_run_inside",
    "one_unbroken_passage",
    "run_second_looks",
]

NEW_ENDS: Final[Mapping[str, int]] = {}
"""The last paragraph of a card the coach has since ruled ends sooner than its committed label does. None
today: `ld-016`'s was retired when version 3 of the golden set took its new label (v1-e09-t39). The reports
on version 2 hold their own counts at it."""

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
    if not _one_run_of_whole_paragraphs(final, numbered):
        return False
    start, end = numbered.passage_range(final.passages[0])
    held = [numbered.passage_range(passage) for passage in answered.passages]
    return start <= min(first for first, _ in held) and end >= max(last for _, last in held)


def one_run_inside(final: CardSelection, answered: CardSelection, numbered: NumberedSnapshot) -> bool:
    """Whether `final` is one passage of whole paragraphs, none before the first or after the last that
    `answered`, what `card.select` said, names (v1-e09-t56)."""
    if not _one_run_of_whole_paragraphs(final, numbered):
        return False
    cut = final.passages[0]
    return cut.first_paragraph >= min(one.first_paragraph for one in answered.passages) and (
        cut.last_paragraph <= max(one.last_paragraph for one in answered.passages)
    )


def _one_run_of_whole_paragraphs(final: CardSelection, numbered: NumberedSnapshot) -> bool:
    if len(final.passages) != 1:
        return False
    start, end = numbered.passage_range(final.passages[0])
    paragraphs = [numbered.paragraph(number) for number in range(1, numbered.paragraph_count + 1)]
    return start in {one.start for one in paragraphs} and end in {one.end for one in paragraphs}


def _paragraph_at(numbered: NumberedSnapshot, position: int) -> int:
    """The paragraph that holds the character at `position`, or the first after it."""
    return next(
        number
        for number in range(1, numbered.paragraph_count + 1)
        if position < numbered.paragraph(number).end
    )


def _the_coachs_cut(coach: CoachMarks, numbered: NumberedSnapshot) -> CardSelection:
    """The coach's card as one run of whole paragraphs. No tag of the coach's is in it: a look reads none."""
    first = _paragraph_at(numbered, min(start for start, _ in coach.segments))
    last = _paragraph_at(numbered, max(end for _, end in coach.segments) - 1)
    return CardSelection.model_validate(
        {
            "passages": [{"first_paragraph": first, "last_paragraph": last}],
            "tag": {"text": "-", "argument_role": "link", "need_alignment": "direct", "confidence": 1.0},
            "rationale": "-",
            "confidence": 1.0,
        }
    )


def _ending_at(coach: CoachMarks, end: int) -> CoachMarks:
    """`coach`'s marks with everything from `end` on left out."""

    def kept(ranges: Sequence[Range]) -> tuple[Range, ...]:
        return tuple((start, min(stop, end)) for start, stop in ranges if start < end)

    return CoachMarks(kept(coach.segments), kept(coach.underline), kept(coach.highlight))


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
    from_the_coachs_cuts: bool,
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
        extend_version=versions.extend,
        trim_version=versions.trim,
        shortens_explanations=shortens_explanations,
    )
    first_call = len(router.calls)
    loaded, numbered = await service.load(snapshot), NumberedSnapshot(text)
    trims = versions.trim is not None
    labelled = versions.extend is not None and labels_what_it_passes(versions.extend)
    shortened = 0
    if from_the_coachs_cuts:
        assert versions.extend is not None, "only a second look is given the coach's own cuts"
        answered = _the_coachs_cut(case.coach, numbered)
        final, look = await selector.look_again(versions.extend, loaded, answered, case.research_need)
    else:
        selected = await selector.select(loaded, case.research_need, card_type)
        answered, final = router.selections[-1], selected.selection
        shortened = int(selected.rationale_shortened_from is not None)
        look = selected.trim if trims else selected.second_look
    assert look is not None or trims or labelled, "a cuts report is of second looks or of trims"
    step = CARD_TRIM_PROMPT_ID if trims else CARD_EXTEND_PROMPT_ID
    calls = [call for call in router.calls[first_call:] if step in (call.prompt_id, call.repaired)]
    cut = final.passages[0]
    first = (
        cut
        if look is None
        else SelectedPassage(first_paragraph=look.first_paragraph, last_paragraph=look.last_paragraph)
    )
    in_one_run = one_run_inside if trims else one_unbroken_passage
    new_end = None if from_the_coachs_cuts or not labelled else NEW_ENDS.get(case.case_id)
    said: dict[str, Any] = {"asked": look is not None} if trims or labelled else {}
    if labelled:
        read = look if isinstance(look, SecondLook) else None
        said["overruled"] = [] if read is None else [kind.value for kind in read.overruled]
    if new_end is not None:
        coach = _ending_at(case.coach, numbered.paragraph(new_end).end)
        said["at_the_coachs_new_end"] = {
            "first_cut": _counted(text.text, coach, numbered, first),
            "cut": _counted(text.text, coach, numbered, cut),
        }
    return {
        "case_ids": list(group.case_ids),
        "event": case.event,
        "source_type": case.source_type,
        "split": split,
        "first_cut": _counted(text.text, case.coach, numbered, first),
        "cut": _counted(text.text, case.coach, numbered, cut),
        "paragraphs_before": first.first_paragraph - cut.first_paragraph,
        "paragraphs_after": cut.last_paragraph - first.last_paragraph,
        **said,
        "usable": look is None or look.metadata is not None,
        "one_passage": in_one_run(final, answered, numbered),
        "calls": len(calls),
        "repairs": sum(1 for call in calls if call.prompt_id == REPAIR_PROMPT_ID),
        "input_tokens": known_sum([call.input_tokens for call in calls]),
        "output_tokens": known_sum([call.output_tokens for call in calls]),
        "cost_usd": cost_of(calls, pricing),
        **shortened_in_a_row(shortened),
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
    from_the_coachs_cuts: bool = False,
    shortens_explanations: bool = True,
) -> tuple[list[dict[str, Any]], list[CallRecord]]:
    """Cut every card in `groups` and look again at each cut, one card at a time; the report's rows, and
    every call made. `from_the_coachs_cuts` looks at the coach's cut of each card and asks `card.select`
    nothing. Raises as :func:`~tests.evals.card_spans.runner.run_groups` does."""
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
            from_the_coachs_cuts=from_the_coachs_cuts,
            shortens_explanations=shortens_explanations,
        )
        for number, group in enumerate(groups, start=1)
    ]
    return rows, counting.calls


def cuts_report(rows: Sequence[Mapping[str, Any]], run: Mapping[str, Any], **made: Any) -> dict[str, Any]:
    """The report `second_look_rule.py` or `trim_rule.py` reads. `made` is how: prompts, routes, models."""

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
