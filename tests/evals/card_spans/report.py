"""The card span eval report: per-card rows, aggregates and the unsupported-text verdict (v1-e09-t03).

What a report holds is the PM's ruling of 2026-12-02 (item 2): metrics, IDs, versions, the model and
counts. Never a tag, a rationale, an offset, a URL or any text, so a report may be committed to the
public repository. The model's own words and offsets go to the local detail folder instead.

* **Cards, not cases.** A duplicate pair (the same snapshot, need and labels under two case IDs) is cut
  once and is one row and one card in every aggregate; `n` counts distinct cards (item 3).
* **Macro is the headline**, the mean of the per-card scores, with micro (pooled characters, pooled
  stretches) beside it (item 4). Read-text completeness's ruled aggregate is the pooled one (item 1).
* **Any unsupported text fails the run**: `unsupported_text_rate` is the share of the cards that quote
  evidence whose evidence is not the snapshot's, and above 0 the run exits 1. A refusal scores 0 and is
  counted, and fails nothing.
* **Selection before markup** (v1-e09-t38): each row and each aggregate also hold
  `selection_before_markup`, the selection's precision, recall and F1 with a card whose markup was refused
  scored on its selection, where today's figures give it 0. It is shown only where it differs from today's
  mean. No rule reads it. A report written before has none, and absent is neither 0 nor a difference.
* **For information**, when a held-out card's selection is a tool's own cut (`selection_origin`,
  v1-e09-t37): held-out selection F1 without it, under `for_information`. No rule reads it. A run with no
  such card has no such key, as before.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans.golden_set import RUN_KEY
from tests.evals.card_spans.metrics import METRICS, CaseCounts, case_scores, f1, ratio, selection_scores
from tests.evals.card_spans.split import DEV, HELD_OUT

from debate_core.application.card_types import EvidenceDoesNotSupportNeed
from debate_core.application.errors import error_code_of_class

__all__ = [
    "UNSUPPORTED_NEED",
    "REPORT_FORMAT",
    "SELECTION_BEFORE_MARKUP",
    "CardResult",
    "RunInfo",
    "aggregate",
    "build_report",
    "exit_status",
    "cuts_unsupported_needs",
    "long_explanation_rule",
    "long_explanations",
    "measurements",
    "render_markdown",
    "STEM_PROMPT_IDS",
    "report_stem",
    "reproduces",
    "scores_selection_before_markup",
    "shortened_in_a_row",
    "shows_selection_before_markup",
    "with_the_dollars_of",
]

REPORT_FORMAT: Final = "card-span-eval-report/1"
DOLLARS: Final = "cost_usd"
"""The one figure a replay is not held to: each card's, the totals' and any nested block's."""
EVENT_ORDER: Final = ("Policy", "LD", "PF")
SOURCE_TYPE_ORDER: Final = ("news", "think tank", "government", "journal", "unknown")
HEADLINE: Final = (
    ("selection_precision", "Selection P"),
    ("selection_recall", "Selection R"),
    ("selection_f1", "Selection F1"),
    ("underline_precision", "Underline P"),
    ("underline_recall", "Underline R"),
    ("read_text_completeness", "Read-text completeness"),
    ("need_alignment_direct", "Need direct"),
)
DIAGNOSTICS: Final = (
    ("underline_recall_within_selection", "Underline R within selection"),
    ("highlight_precision", "Highlight P"),
    ("highlight_recall", "Highlight R"),
)


SELECTION_BEFORE_MARKUP: Final = "selection_before_markup"
"""The key, in a row and in an aggregate, of the selection's scores whatever became of its markup."""
BEFORE_MARKUP_TITLE: Final = "Selection F1 before markup"

UNSUPPORTED_NEED: Final = error_code_of_class(EvidenceDoesNotSupportNeed)
"""Why a card was not made, in its row's `refused`, when the answer says it does not support the need."""


@dataclass(frozen=True)
class CardResult:
    """One distinct card's outcome: what a report row and the aggregates are made of. Never text."""

    case_ids: tuple[str, ...]
    event: str
    source_type: str
    split: str
    counts: CaseCounts
    refused: tuple[str, ...] = ()
    unsupported: tuple[str, ...] = ()
    evidence_characters: int = 0
    need_alignment: str | None = None
    calls: int = 0
    repairs: int = 0
    input_tokens: int | None = 0
    output_tokens: int | None = 0
    cost_usd: float | None = 0.0
    tool_cut: bool = False
    """The coach's selection is one the platform cut and the coach kept (v1-e09-t37)."""
    explanations_shortened: int = 0
    """How many of the card's kept answers had their explanation shortened in code (v1-e09-t62)."""
    second_answer: str | None = None
    """What became of the second question asked because every word was underlined (`SecondAnswer`,
    v1-e09-t58); None for a card not asked about again."""
    every_word_underlined: bool = False
    """The card was delivered with every word underlined, in a run that checks (v1-e09-t58)."""
    whole_sentences_left_off: bool = False
    """Growing to whole sentences was left off the card, which it would have filled (v1-e09-t58)."""
    second_selection: str | None = None
    """What became of the question asked because the passages lay far apart (`SecondSelection`, v1-e09-t73);
    None for a card not asked about."""
    selection_alone: CaseCounts | None = None
    """The selection's counts of a card whose markup was refused, which `counts` leaves at 0 (v1-e09-t38);
    None for any other card, whose `counts` say all there is of its selection."""

    @property
    def selection_before_markup(self) -> dict[str, float]:
        """The selection's precision, recall and F1, whatever became of its markup."""
        return selection_scores(self.counts if self.selection_alone is None else self.selection_alone)


@dataclass(frozen=True)
class RunInfo:
    """How the run was made: mode, split, the route and its model, the prompts, the date and commit."""

    mode: str
    split: str
    split_digest: str
    route_name: str
    route: Mapping[str, Any]
    prompts: Sequence[Mapping[str, str]]
    answered_by: Sequence[str]
    date: str
    commit: str
    markup_snap_and_merge: str | None = None
    """The revision of `card.markup`'s snap and merge the cut ran, or None for none (v1-e09-t10)."""
    replay_of: str | None = None
    """For a replayed report, the file name of the recorded report it replays (v1-e09-t10)."""
    prompt_routes: Mapping[str, Mapping[str, Any]] | None = None
    """The card prompts sent on routes of their own, each route's fields (v1-e09-t12); a report with
    none has no `prompt_routes` key, as before."""
    sample: int | None = None
    """Which of several recordings of the same versions and route this run is, from 1 (v1-e09-t17); a
    report that is none has no `sample` key, as before."""
    repair_schemas: Mapping[str, str] | None = None
    """For each prompt the run repaired, the SHA-256 of the answer schema its `model.repair` calls
    carried (v1-e09-t23); a run that repaired nothing has no `repair_schemas` key."""
    cards_cut_partway_through_a_paragraph: int = 0
    """How many of the run's cards were cut partway through a paragraph (v1-e09-t25); a run with none, as
    every run since is, has no such key."""
    cards_cut_as_several_passages: int = 0
    """How many of the run's cards were cut as several passages, with text left out between them
    (v1-e09-t43); a run with none, as every run since is, has no such key."""
    golden_set: str | None = None
    """The digest of the golden set the run was scored on (`golden_set.py`, v1-e09-t18); a report written
    before names none, and counts as version 1 of the set."""
    markup_sentence_rule: str | None = None
    """The sentence rule a labelled `card.markup` version is shown with (v1-e09-t18); a run at one that
    answers in offsets has no such key."""
    card_types: str | None = None
    """:data:`NO_CARD_TYPES` for a run that gave no type to a version that reads one (v1-e09-t34); any other
    run has no such key."""
    whole_sentences: bool = False
    """Whether code grew the underlining to whole sentences (v1-e09-t45); a run that did not has no such
    key."""
    long_explanations: str | None = None
    """The revision of the rule that keeps an answer whose only fault is a long explanation (v1-e09-t62);
    None for a run that repaired such answers, as every run before the rule did, which has no such key."""
    checks_every_word: bool = False
    """Whether a card with every word underlined was asked about again (v1-e09-t58); a run that asked
    nothing has no `every_word_underlined` key."""
    far_passages: str | None = None
    """The revision of the rule for far-apart passages a run that asks about them used (v1-e09-t73); a run
    that asks nothing has no such key."""
    only_cards: Sequence[str] = ()
    """The only cards the run cut, by the ids it was given (v1-e09-t58); a run of a whole split has no such
    key."""


def _mean(values: Sequence[float | None]) -> float | None:
    present = [value for value in values if value is not None]
    return fmean(present) if present else None


def _micro(results: Sequence[CardResult]) -> dict[str, float | None]:
    counts = [result.counts for result in results]

    def total(name: str, chosen: Sequence[CaseCounts] = counts) -> int:
        return sum(getattr(one, name) for one in chosen)

    highlighted = [one for one in counts if one.highlight_coach]
    precision = ratio(total("selection_both"), total("selection_model"))
    recall = ratio(total("selection_both"), total("selection_coach"))
    stretches = total("read_stretches")
    in_selection = total("underline_coach_in_selection")
    return {
        "selection_precision": precision,
        "selection_recall": recall,
        "selection_f1": f1(precision, recall),
        "underline_precision": ratio(total("underline_both"), total("underline_model")),
        "underline_recall": ratio(total("underline_both"), total("underline_coach")),
        "read_text_completeness": ratio(total("read_stretches_covered"), stretches) if stretches else None,
        "need_alignment_direct": ratio(sum(1 for one in counts if one.need_alignment_direct), len(counts)),
        "underline_recall_within_selection": (
            ratio(total("underline_both"), in_selection) if in_selection else None
        ),
        "highlight_precision": (
            ratio(total("highlight_both", highlighted), total("highlight_model", highlighted))
            if highlighted
            else None
        ),
        "highlight_recall": (
            ratio(total("highlight_both", highlighted), total("highlight_coach", highlighted))
            if highlighted
            else None
        ),
    }


def aggregate(results: Sequence[CardResult]) -> dict[str, Any]:
    """One table cell: `n` distinct cards, refusals, unsupported cards, and every metric, macro and micro."""
    scores = [case_scores(result.counts) for result in results]
    selections = [result.selection_before_markup for result in results]
    return {
        "n": len(results),
        "refused": sum(1 for result in results if result.refused),
        "unsupported": sum(1 for result in results if result.unsupported),
        "read_text_cards": sum(1 for result in results if result.counts.read_stretches),
        "read_stretches": sum(result.counts.read_stretches for result in results),
        "macro": {metric: _mean([score[metric] for score in scores]) for metric in METRICS},
        SELECTION_BEFORE_MARKUP: {
            name: _mean([selection[name] for selection in selections])
            for name in ("precision", "recall", "f1")
        },
        "micro": _micro(results) if results else dict.fromkeys(METRICS),
    }


def _ordered(values: set[str], order: Sequence[str]) -> list[str]:
    return [value for value in order if value in values] + sorted(values - set(order))


def _breakdown(results: Sequence[CardResult]) -> dict[str, Any]:
    events = _ordered({result.event for result in results}, EVENT_ORDER)
    sources = _ordered({result.source_type for result in results}, SOURCE_TYPE_ORDER)
    return {
        "overall": aggregate(results),
        "by_event": {event: aggregate([r for r in results if r.event == event]) for event in events},
        "by_source_type": {
            source: aggregate([r for r in results if r.source_type == source]) for source in sources
        },
    }


def _known_sum[NumberT: (int, float)](values: Sequence[NumberT | None]) -> NumberT | None:
    if any(value is None for value in values):
        return None
    return sum(value for value in values if value is not None)  # type: ignore[return-value]


def _row(result: CardResult) -> dict[str, Any]:
    return {
        "case_ids": list(result.case_ids),
        "duplicate": len(result.case_ids) > 1,
        "event": result.event,
        "source_type": result.source_type,
        "split": result.split,
        "refused": list(result.refused),
        "unsupported": list(result.unsupported),
        "need_alignment": result.need_alignment,
        "counts": asdict(result.counts),
        "scores": case_scores(result.counts),
        SELECTION_BEFORE_MARKUP: result.selection_before_markup,
        "calls": result.calls,
        "repairs": result.repairs,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "cost_usd": result.cost_usd,
        **shortened_in_a_row(result.explanations_shortened),
        **_every_word_in_a_row(result),
        **({} if result.second_selection is None else {"second_selection": result.second_selection}),
    }


def _every_word_in_a_row(result: CardResult) -> dict[str, Any]:
    """What a card's row adds when every word of it was underlined, or would have been (v1-e09-t58)."""
    return {
        **({"second_answer": result.second_answer} if result.second_answer is not None else {}),
        **({"every_word_underlined": True} if result.every_word_underlined else {}),
        **({"whole_sentences_left_off": True} if result.whole_sentences_left_off else {}),
    }


def _every_word_in_a_run(results: Sequence[CardResult]) -> dict[str, Any]:
    """What a run that checks counts: how often it asked again, what was kept, and the step left off."""
    asked = [result.second_answer for result in results if result.second_answer is not None]
    return {
        "every_word_underlined": {
            "asked_again": len(asked),
            "second_answers": {became: asked.count(became) for became in sorted(set(asked))},
            "whole_sentences_left_off": sum(result.whole_sentences_left_off for result in results),
            "delivered": sum(result.every_word_underlined for result in results),
        }
    }


def _far_passages_in_a_run(rule: str | None, results: Sequence[CardResult]) -> dict[str, Any]:
    """What a run that asks about far-apart passages says of it: the rule, how often, and what was kept."""
    if rule is None:
        return {}
    asked = [result.second_selection for result in results if result.second_selection is not None]
    became = {outcome: asked.count(outcome) for outcome in sorted(set(asked))}
    return {"far_passages": {"rule": rule, "asked": len(asked), "second_selections": became}}


def shortened_in_a_row(count: int) -> dict[str, int]:
    """What a card's row adds when answers of it were kept with a shortened explanation; nothing for none."""
    return {"explanations_shortened": count} if count else {}


def long_explanations(rule: str | None, shortened: int) -> dict[str, Any]:
    """What a report's run says of the rule for long explanations (v1-e09-t62): its revision and how many
    answers it kept. A run without the rule says nothing, as before."""
    return {} if rule is None else {"long_explanations": {"rule": rule, "shortened": shortened}}


def long_explanation_rule(report: Mapping[str, Any]) -> str | None:
    """The revision of the rule for long explanations a report was made with, or None for none."""
    named = (report.get("run") or {}).get("long_explanations")
    return None if named is None else str(named["rule"])


def cuts_unsupported_needs(report: Mapping[str, Any]) -> bool:
    """Whether a report's run cut a card from an answer that does not support its need, as every run before
    v1-e09-t70 did: a row says `tangential`, and does not say that it is why there is no card."""
    return any(
        row.get("need_alignment") == "tangential" and UNSUPPORTED_NEED not in (row.get("refused") or ())
        for row in report.get("cards") or ()
    )


def _for_information(results: Sequence[CardResult]) -> dict[str, Any]:
    """Held-out selection F1 without the cards a tool cut (v1-e09-t37), when a held-out card is one."""
    held_out = [result for result in results if result.split == HELD_OUT]
    left_out = [result for result in held_out if result.tool_cut]
    if not left_out:
        return {}
    kept = [result for result in held_out if not result.tool_cut]
    return {
        "for_information": {
            "held_out_selection_f1_without_tool_cuts": {
                "left_out": [list(result.case_ids) for result in left_out],
                "cards": len(kept),
                "macro": _mean([case_scores(result.counts)["selection_f1"] for result in kept]),
            }
        }
    }


def build_report(results: Sequence[CardResult], run: RunInfo) -> dict[str, Any]:
    """The report of one run: run details, prompts and route, the verdict, totals, aggregates, rows."""
    quoting = [result for result in results if result.evidence_characters]
    unsupported = [result for result in quoting if result.unsupported]
    evidence_characters = sum(result.evidence_characters for result in quoting)
    unsupported_characters = sum(result.evidence_characters for result in unsupported)
    aggregates = {"all": _breakdown(results)}
    for split in (DEV, HELD_OUT):
        chosen = [result for result in results if result.split == split]
        if chosen:
            aggregates[split] = _breakdown(chosen)
    return {
        "format": REPORT_FORMAT,
        "run": {
            "mode": run.mode,
            "split": run.split,
            "split_digest": run.split_digest,
            "route_name": run.route_name,
            "date": run.date,
            "commit": run.commit,
            "markup_snap_and_merge": run.markup_snap_and_merge,
            **({"replay_of": run.replay_of} if run.replay_of is not None else {}),
            **({"sample": run.sample} if run.sample is not None else {}),
            **({"repair_schemas": dict(sorted(run.repair_schemas.items()))} if run.repair_schemas else {}),
            **(
                {"cards_cut_partway_through_a_paragraph": run.cards_cut_partway_through_a_paragraph}
                if run.cards_cut_partway_through_a_paragraph
                else {}
            ),
            **(
                {"cards_cut_as_several_passages": run.cards_cut_as_several_passages}
                if run.cards_cut_as_several_passages
                else {}
            ),
            **({RUN_KEY: run.golden_set} if run.golden_set is not None else {}),
            **(
                {"markup_sentence_rule": run.markup_sentence_rule}
                if run.markup_sentence_rule is not None
                else {}
            ),
            **({"card_types": run.card_types} if run.card_types is not None else {}),
            **({"whole_sentences": True} if run.whole_sentences else {}),
            **long_explanations(
                run.long_explanations, sum(result.explanations_shortened for result in results)
            ),
            **(_every_word_in_a_run(results) if run.checks_every_word else {}),
            **_far_passages_in_a_run(run.far_passages, results),
            **({"only_cards": sorted(run.only_cards)} if run.only_cards else {}),
        },
        "prompts": [dict(prompt) for prompt in run.prompts],
        "route": dict(run.route),
        **(
            {"prompt_routes": {prompt_id: dict(route) for prompt_id, route in run.prompt_routes.items()}}
            if run.prompt_routes
            else {}
        ),
        "answered_by": list(run.answered_by),
        "unsupported_text_rate": ratio(len(unsupported), len(quoting)),
        "unsupported": {
            "cards": len(unsupported),
            "cards_with_evidence": len(quoting),
            "characters": unsupported_characters,
            "evidence_characters": evidence_characters,
            "character_rate": ratio(unsupported_characters, evidence_characters),
        },
        "totals": {
            "cards": len(results),
            "cases": sum(len(result.case_ids) for result in results),
            "calls": sum(result.calls for result in results),
            "repairs": sum(result.repairs for result in results),
            "input_tokens": _known_sum([result.input_tokens for result in results]),
            "output_tokens": _known_sum([result.output_tokens for result in results]),
            "cost_usd": _known_sum([result.cost_usd for result in results]),
        },
        "aggregates": aggregates,
        **_for_information(results),
        "cards": [_row(result) for result in results],
    }


def exit_status(report: Mapping[str, Any]) -> int:
    """1 when any card quotes evidence its snapshot does not hold at the model's offsets; else 0."""
    return 1 if report["unsupported_text_rate"] > 0 or report["unsupported"]["cards"] > 0 else 0


STEM_PROMPT_IDS: Final = (
    "card.select",
    "card.select_again",
    "card.extend",
    "card.trim",
    "card.markup",
    "card.mark_again",
)
"""The prompts a report's file name carries, those its run used. The report's `prompts` also names
`model.repair` (v1-e09-t09), which the name leaves out, so a round's report is named as its cassette root
is."""


NO_CARD_TYPES: Final = "none"
"""`run.card_types` of a run that gave no card its type; `scripts/compare_evals.py` reads it."""

GOLDEN_SUFFIX: Final = "__golden-"
"""What the name of a report on a later version of the golden set adds: `<name>__golden-<N>`."""


def report_stem(
    prompts: Sequence[Mapping[str, str]], model_id: str, split: str, golden_version: int | None = None
) -> str:
    """`<card prompt versions>__<model>`, with `__<split>` unless the run was the whole corpus, and
    `__golden-<N>` for a listed version of the golden set after the first (v1-e09-t37, the PM's ruling
    Q3 A of 2026-12-22): version 1's reports keep the names they have, and none is written over."""
    versions = "+".join(
        f"{prompt['prompt_id']}-{prompt['version']}"
        for prompt in prompts
        if prompt["prompt_id"] in STEM_PROMPT_IDS
    )
    model = model_id.replace(":", "-").replace("/", "-")
    golden = "" if golden_version in (None, 1) else f"{GOLDEN_SUFFIX}{golden_version}"
    return f"{versions}__{model}" + ("" if split == "all" else f"__{split}") + golden


def measurements(report: Mapping[str, Any]) -> dict[str, Any]:
    """Everything but the run's own details: what a replay must reproduce of its recording, dollars apart."""
    return {key: value for key, value in report.items() if key != "run"}


def scores_selection_before_markup(report: Mapping[str, Any]) -> bool:
    """Whether every card's row has its selection scored before its markup: a report made since v1-e09-t38."""
    return all(SELECTION_BEFORE_MARKUP in row for row in report["cards"])


def reproduces(recorded: Mapping[str, Any], replay: Mapping[str, Any]) -> bool:
    """Whether `replay` measures what `recorded` does, figure for figure, dollars left out.

    A report's dollars are its tokens at the prices of the day it was made, and a replay's at today's, so
    they differ once a price changes; each card's tokens are compared (v1-e05-t26, the PM's ruling of
    2026-12-31).

    A recorded report without the selection before markup was made before it was scored, so the replay's is
    left out. One that has it, in every row or in some, is held to it like to every other figure.
    """
    measured = measurements(replay)
    if not scores_selection_before_markup(recorded):
        measured = _without(SELECTION_BEFORE_MARKUP, measured)
    return _without(DOLLARS, measurements(recorded)) == _without(DOLLARS, measured)


def with_the_dollars_of(recorded: Mapping[str, Any], replay: Mapping[str, Any]) -> dict[str, Any]:
    """`replay` with the dollars of the report it reproduces, wherever that report has them."""
    return _with_dollars(recorded, replay)


def _with_dollars(recorded: Any, replay: Any) -> Any:
    if isinstance(replay, Mapping) and isinstance(recorded, Mapping):
        return {
            key: held
            if key not in recorded
            else recorded[key]
            if key == DOLLARS
            else _with_dollars(recorded[key], held)
            for key, held in replay.items()
        }
    if isinstance(replay, list) and isinstance(recorded, list) and len(replay) == len(recorded):
        return [_with_dollars(old, new) for old, new in zip(recorded, replay, strict=True)]
    return replay


def _without(left_out: str, value: Any) -> Any:
    """`value` with every `left_out` key in it, at any depth, gone."""
    if isinstance(value, Mapping):
        return {key: _without(left_out, held) for key, held in value.items() if key != left_out}
    return [_without(left_out, held) for held in value] if isinstance(value, list) else value


def shows_selection_before_markup(cell: Mapping[str, Any]) -> bool:
    """Whether an aggregate's second selection mean differs from today's, so that it is worth showing."""
    return (
        SELECTION_BEFORE_MARKUP in cell
        and cell[SELECTION_BEFORE_MARKUP]["f1"] != cell["macro"]["selection_f1"]
    )


# --------------------------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------------------------


def _number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def _rate(value: float) -> str:
    return "0" if value == 0 else f"{value:.4f}"


def _table(rows: Sequence[tuple[str, Mapping[str, Any]]], kind: str, label: str) -> list[str]:
    columns = (*HEADLINE, *DIAGNOSTICS)
    titles = [title for _, title in columns]
    before_markup = kind == "macro" and any(shows_selection_before_markup(cell) for _, cell in rows)
    if before_markup:
        titles.append(BEFORE_MARKUP_TITLE)
    lines = [
        f"| {label} | n | Refused | Unsupported | " + " | ".join(titles) + " |",
        "|---|---|---|---|" + "---|" * len(titles),
    ]
    for name, cell in rows:
        scores = [cell[kind][metric] for metric, _ in columns]
        if before_markup:
            scores.append(cell[SELECTION_BEFORE_MARKUP]["f1"])
        values = " | ".join(_number(score) for score in scores)
        lines.append(f"| {name} | {cell['n']} | {cell['refused']} | {cell['unsupported']} | {values} |")
    return lines


def _replayed(run: Mapping[str, Any]) -> list[str]:
    """For a replayed report, a paragraph naming the record it replays (v1-e09-t10)."""
    if run.get("replay_of") is None:
        return []
    return [
        f"A replay by this checkout of the recorded report `{run['replay_of']}`: the answers its "
        "cassettes hold, cut as this checkout cuts them, the card.markup answers snapped to whole words "
        f"and merged (markup snap and merge revision {run.get('markup_snap_and_merge')}); no model was "
        "called. The recorded report stands beside it as the record of what was recorded.",
        "",
    ]


def _shortened(run: Mapping[str, Any]) -> list[str]:
    """For a run made with the rule for long explanations, a paragraph counting what it kept (v1-e09-t62)."""
    kept = run.get("long_explanations")
    if kept is None:
        return []
    answers = f"{kept['shortened']} answer{'' if kept['shortened'] == 1 else 's'}"
    return [
        f"Explanations shortened: {answers} whose only fault was a too-long explanation, kept with no repair "
        f"(rule revision {kept['rule']}).",
        "",
    ]


def _asked_again(run: Mapping[str, Any]) -> list[str]:
    """For a run that asks about a card with every word underlined, a paragraph of its counts (v1-e09-t58)."""
    checked = run.get("every_word_underlined")
    if checked is None:
        return []
    each = ", ".join(f"{name} {count}" for name, count in checked["second_answers"].items())
    became = f" ({each})" if each else ""
    return [
        f"Every word underlined: asked about again {checked['asked_again']}{became}, "
        f"whole sentences left off {checked['whole_sentences_left_off']}, delivered with every word "
        f"underlined {checked['delivered']}.",
        "",
    ]


def _far_apart(run: Mapping[str, Any]) -> list[str]:
    """For a run that asks about far-apart passages, a paragraph of its counts (v1-e09-t73)."""
    checked = run.get("far_passages")
    if checked is None:
        return []
    each = ", ".join(f"{name} {count}" for name, count in checked["second_selections"].items())
    return [
        f"Passages far apart: asked for one passage {checked['asked']}{f' ({each})' if each else ''} "
        f"(rule revision {checked['rule']}).",
        "",
    ]


def _before_markup(aggregates: Mapping[str, Any]) -> list[str]:
    """What the second selection mean is, for a report whose tables show it (v1-e09-t38)."""
    if not any(shows_selection_before_markup(cell["overall"]) for cell in aggregates.values()):
        return []
    return [
        f'"{BEFORE_MARKUP_TITLE}" also scores the selection of a card whose card.markup answer was refused, '
        "which every other column gives 0. It is for information: no rule reads it.",
        "",
    ]


def _own_routes(report: Mapping[str, Any]) -> str:
    """The card prompts sent on routes of their own (v1-e09-t12), as sentences; "" for none."""
    sentences = []
    for prompt_id, route in (report.get("prompt_routes") or {}).items():
        effort = "the model's default" if route.get("effort") is None else route["effort"]
        sentences.append(
            f" {prompt_id} on a route of its own: `{route['model_id']}` (provider `{route['provider']}`, "
            f"max_tokens {route['max_tokens']}, effort {effort})."
        )
    return "".join(sentences)


def _information(report: Mapping[str, Any]) -> list[str]:
    """The figure no rule reads: held-out selection F1 without the cards a tool cut (v1-e09-t37)."""
    figure = (report.get("for_information") or {}).get("held_out_selection_f1_without_tool_cuts")
    if figure is None:
        return []
    left_out = ", ".join(case_id for case_ids in figure["left_out"] for case_id in case_ids)
    cards = f"{figure['cards']} card{'' if figure['cards'] == 1 else 's'}"
    return [
        "",
        f"For information only, read by no rule: held-out selection F1 without {left_out}, whose selection "
        f"is a tool's own cut, is {_number(figure['macro'])} (macro, {cards}).",
    ]


def render_markdown(report: Mapping[str, Any]) -> str:
    """The report for a reader: headline by split, then by event and source type, then every card."""
    route = report["route"]
    run = report["run"]
    prompts = ", ".join(f"{prompt['prompt_id']} {prompt['version']}" for prompt in report["prompts"])
    temperature = "the route's default" if route.get("temperature") is None else route["temperature"]
    # Provider and effort are in reports written since v1-e09-t12; an earlier report's line is unchanged.
    provider = f"provider `{route['provider']}`, " if "provider" in route else ""
    effort = ""
    if "effort" in route:
        effort = ", effort the model's default" if route["effort"] is None else f", effort {route['effort']}"
    unsupported = report["unsupported"]
    aggregates = report["aggregates"]
    lines = [
        "# Card span evaluation",
        "",
        f"{prompts} on `{route.get('model_id')}` ({provider}route `{run['route_name']}`, max_tokens "
        f"{route.get('max_tokens')}{effort}, temperature {temperature}).{_own_routes(report)} Split "
        f"`{run['split']}`, mode "
        f"`{run['mode']}`, {run['date']}, commit `{run['commit'][:12]}`. Written by "
        "`scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.",
        "",
        *_replayed(run),
        *_shortened(run),
        *_asked_again(run),
        *_far_apart(run),
        f"unsupported_text_rate: {_rate(report['unsupported_text_rate'])} ({unsupported['cards']} of "
        f"{unsupported['cards_with_evidence']} cards with evidence; {unsupported['characters']} of "
        f"{unsupported['evidence_characters']} evidence characters)",
        "",
        "Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct "
        "cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; "
        "micro pools the characters (and, for read-text completeness, the stretches, which is its "
        "ruled aggregate).",
        "",
        *_before_markup(aggregates),
        "## Headline (macro)",
        "",
        *_table([(split, cell["overall"]) for split, cell in aggregates.items()], "macro", "Split"),
        *_information(report),
        "",
        "## Pooled (micro)",
        "",
        *_table([(split, cell["overall"]) for split, cell in aggregates.items()], "micro", "Split"),
    ]
    for split, cell in aggregates.items():
        lines += ["", f"## By event and source type: {split} (macro)", ""]
        lines += _table(list(cell["by_event"].items()), "macro", "Event")
        lines += [""]
        lines += _table(list(cell["by_source_type"].items()), "macro", "Source type")
    totals = report["totals"]
    lines += [
        "",
        "## Cards",
        "",
        f"{totals['cards']} cards ({totals['cases']} cases), {totals['calls']} calls, {totals['repairs']} "
        f"repairs, tokens {totals['input_tokens']} in and {totals['output_tokens']} out, cost "
        f"{totals['cost_usd']} USD.",
        "",
        "| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P "
        "| Underline R | Read-text completeness | Need | Refused | Unsupported |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in report["cards"]:
        scores = row["scores"]
        lines.append(
            f"| {', '.join(row['case_ids'])} | {row['event']} | {row['source_type']} | {row['split']} | "
            + " | ".join(
                _number(scores[metric])
                for metric in (
                    "selection_precision",
                    "selection_recall",
                    "selection_f1",
                    "underline_precision",
                    "underline_recall",
                    "read_text_completeness",
                )
            )
            + f" | {row['need_alignment'] or 'n/a'} | {', '.join(row['refused']) or '-'} | "
            f"{', '.join(row['unsupported']) or '-'} |"
        )
    return "\n".join(lines) + "\n"
