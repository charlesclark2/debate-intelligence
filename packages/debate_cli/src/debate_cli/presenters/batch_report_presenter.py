"""What `search --auto-cut N` prints and writes: the per-result table and the report (`v1-e08-t06`).

Rendering only. Which results were cut, skipped or failed, and why the run ended, are
:class:`~debate_core.application.batch_cut_service.BatchCutService`'s, read off its
:class:`~debate_core.application.batch_cut_service.BatchReport`; nothing here decides a status.

## The table

One row per result the batch tried, in rank order: its rank, URL, access status, card status, the
reason codes and the cost of its model calls. When a card has a warning, a last column says "see below",
and right under the table each such card is named by its rank and title with its warnings, in `cut`'s own
words (:mod:`debate_cli.presenters.card_notes`, v1-e09-t57). Then the search's provider footer (so a partial
search is never silent, even when N cards were verified), then where the bundle, its manifest and
the report were written, and what the model calls cost: the cuts' and, when it is more, the whole
command's, which `--max-cost` limits (v1-e08-t22).

The status ROBOTS_DISALLOWED covers three cases, so each result that has it gets a line that says what is
known (v1-e04-t12), in the words of its `details`.

Under `find`'s and `search --auto-cut`'s table the first line says how many articles were tried, read and
not read, and why the run stopped (v1-e43-t13). `daily --auto-cut` reads no more than its digest's results,
and keeps its caption, `Stopped: ...`.

## The report

`<bundle stem>.report.json` beside the bundle (v1-e08-t18), the path `AutoCutFiles.report` is given.

:func:`report_payload`: the run's settings, why it ended, the providers that did not answer in full,
the cuts' cost (`cost_usd`) and beside it the whole command's (`command_cost_usd`, the budget run's,
v1-e08-t22), the files, and every entry with its `section`, `verified` or `unverified`, which is
where its card is in the bundle, and each warning of its card under the key `cut --json` has for it,
absent when there is nothing to say, as in a report an older build wrote. It is also the `auto_cut`
object of the `--json` output. `articles` counts what the first line under the table does; a report an
older build wrote has none. :func:`~debate_cli.search_auto_cut.auto_cut` adds `stages`, what became of each
article (v1-e43-t02). It holds ranks, URLs, titles, statuses, codes, ids, costs and the
warnings' counts and authors' names: never evidence text, an article's missing words, a tag or a
cite, which are the bundle's.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from debate_cli.exit_codes import ExitCode
from debate_cli.output import CommandFailure, JsonValue, TableSpec
from debate_cli.presenters.card_notes import card_warning_fields, card_warnings, on_one_line
from debate_cli.presenters.search_presenter import footer_lines
from debate_core.application.batch_cut_service import (
    BatchEntry,
    BatchEntryStatus,
    BatchNeed,
    BatchReport,
    BatchStopReason,
    ReadingLimits,
)
from debate_core.application.federated_search import partial_providers
from debate_core.application.federated_search_types import SearchOutcome
from debate_core.domain import AccessStatus

__all__ = [
    "AUTO_CUT_SHORT_CODE",
    "BUDGET_EXCEEDED_CODE",
    "AutoCutFiles",
    "AutoCutSettings",
    "batch_report_table",
    "entry_json",
    "exit_code_for_batch",
    "report_failure",
    "report_payload",
    "report_table",
]

AUTO_CUT_SHORT_CODE = "AUTO_CUT_SHORT"
BUDGET_EXCEEDED_CODE = "BUDGET_EXCEEDED"
_MISSING_FIXTURE_CODE = "MISSING_FIXTURE_ERROR"
"""A cut refused because nobody recorded its model call: what the line under the table counts."""

_STOP_WORDS = {
    BatchStopReason.COMPLETE: "every card wanted is VERIFIED",
    BatchStopReason.CANDIDATES_EXHAUSTED: "every result was tried",
    BatchStopReason.ALL_REMAINING_INACCESSIBLE: "every other result was inaccessible",
    BatchStopReason.BUDGET_EXCEEDED: "the budget guard refused a model call",
    BatchStopReason.READ_LIMIT_REACHED: "it read as many articles as one run may",
    BatchStopReason.TRIED_LIMIT_REACHED: "it tried as many articles as one run may",
    BatchStopReason.TIME_LIMIT_REACHED: "it had run for 10 minutes",
}


@dataclass(frozen=True, slots=True)
class AutoCutSettings:
    """What the command line asked of the batch, as the report records it."""

    wanted: int
    concurrency: int
    card_format: str
    max_cost_usd: float | None


@dataclass(frozen=True, slots=True)
class AutoCutFiles:
    """Where the batch wrote: the bundle and its manifest only when a card was cut, and the report.

    With no card cut, `bundle` and `manifest` are None, written as null: the report then says that this
    run wrote no bundle, whatever bundle of the same name an earlier run left beside it (v1-e08-t18).
    """

    report: Path
    bundle: Path | None = None
    manifest: Path | None = None


def exit_code_for_batch(report: BatchReport) -> ExitCode:
    """0 only when N cards are VERIFIED; 9 when the budget stopped it short; 8 when the results ran out."""
    if report.complete:
        return ExitCode.OK
    if report.stop_reason is BatchStopReason.BUDGET_EXCEEDED:
        return ExitCode.BUDGET_EXCEEDED
    return ExitCode.AUTO_CUT_SHORT


def _cost(value: float | None) -> str:
    return "unpriced" if value is None else f"${value:.4f}"


def _partial_providers(outcome: SearchOutcome) -> list[str]:
    return list(partial_providers(outcome.provider_statuses, uncounted=outcome.uncounted))


def _section(entry: BatchEntry) -> str | None:
    """Where the entry's card is in the bundle: the verified block, the UNVERIFIED section, or nowhere."""
    if entry.result is None:
        return None
    return "verified" if entry.is_verified else "unverified"


def entry_json(entry: BatchEntry) -> dict[str, JsonValue]:
    """One entry of the report: what became of one result the batch tried."""
    return {
        "rank": entry.rank,
        "url": entry.url,
        "title": entry.title,
        "status": entry.verdict,
        "section": _section(entry),
        "access_status": entry.access_status.value if entry.access_status is not None else None,
        "fetched": entry.fetched,
        "reasons": list(entry.reasons),
        "details": list(entry.details),
        "card_id": entry.card_id,
        "snapshot_id": entry.snapshot_id,
        "cost_usd": entry.cost_usd,
        **(card_warning_fields(entry.result) if entry.result is not None else {}),
    }


def report_payload(
    report: BatchReport,
    outcome: SearchOutcome,
    need: BatchNeed,
    settings: AutoCutSettings,
    files: AutoCutFiles,
) -> dict[str, JsonValue]:
    """The report, `<bundle stem>.report.json`, and the `auto_cut` object of the `--json` output."""
    return {
        "search_id": outcome.search.search_id,
        "query": outcome.search.query,
        "block": need.heading,
        "argument": need.argument,
        "need": need.need,
        "wanted": settings.wanted,
        "concurrency": settings.concurrency,
        "card_format": settings.card_format,
        "max_cost_usd": settings.max_cost_usd,
        "verified": len(report.verified),
        "unverified": len(report.unverified),
        "complete": report.complete,
        "stop_reason": report.stop_reason.value,
        "search_status": outcome.status.value,
        "partial_providers": list[JsonValue](_partial_providers(outcome)),
        "cost_usd": report.cost_usd,
        "command_cost_usd": report.command_cost_usd,
        "bundle": str(files.bundle) if files.bundle is not None else None,
        "manifest": str(files.manifest) if files.manifest is not None else None,
        "report": str(files.report),
        **({"articles": _article_counts(report, report.limits)} if report.limits is not None else {}),
        "entries": [entry_json(entry) for entry in report.entries],
    }


def _article_counts(report: BatchReport, limits: ReadingLimits) -> dict[str, JsonValue]:
    return {
        "tried": len(report.entries),
        "read": report.articles_read,
        "could_not_be_read": report.could_not_be_read,
        "held_too_little_text": report.short_texts,
        "most_read": limits.articles_read,
        "most_tried": limits.results_tried,
    }


def _articles_line(report: BatchReport) -> str:
    """How many articles were tried, read and not read, and what ended the run, in one line."""
    counts = (
        f"{len(report.entries)} tried, {report.articles_read} read, "
        f"{report.could_not_be_read} could not be read"
    )
    if report.short_texts:
        counts += f", {report.short_texts} held too little text to count"
    return f"Articles: {counts}. Stopped: {_STOP_WORDS[report.stop_reason]}."


def _title(report: BatchReport, heading: str) -> str:
    title = f"{len(report.verified)} of {report.wanted} cards VERIFIED for {heading}"
    return title if report.complete else f"SHORT: {title}"


def report_table(
    report: BatchReport,
    outcome: SearchOutcome,
    need: BatchNeed,
    files: AutoCutFiles,
    *,
    replay_is_the_default: bool,
) -> TableSpec:
    """The per-result table, then the provider footer, the files and the total cost.

    With `replay_is_the_default` (the container's
    :meth:`~debate_cli.container.ServiceContainer.replay_is_the_default`), a last line counts the
    results refused because nobody recorded their calls (`v1-e06-t09`).
    """
    return batch_report_table(
        report, footer_lines(outcome), need.heading, files, replay_is_the_default=replay_is_the_default
    )


def batch_report_table(
    report: BatchReport,
    footer: list[str],
    heading: str,
    files: AutoCutFiles,
    *,
    replay_is_the_default: bool,
) -> TableSpec:
    """:func:`report_table` over any footer: a search's, or a daily digest's (v1-e08-t07)."""
    rows = [
        (
            str(entry.rank),
            entry.url,
            entry.access_status.value if entry.access_status is not None else "",
            entry.verdict,
            ", ".join(entry.reasons),
            _cost(entry.cost_usd),
        )
        for entry in report.entries
    ]
    warned = {entry.rank: lines for entry in report.entries if (lines := _warning_lines(entry))}
    columns = ("Rank", "URL", "Access", "Card", "Reasons", "Cost")
    if warned:
        columns = (*columns, "Check")
        rows = [
            (*row, "see below" if entry.rank in warned else "")
            for row, entry in zip(rows, report.entries, strict=True)
        ]
    articles = [_articles_line(report)] if report.limits is not None else []
    robots = [
        f"Result {entry.rank}: {'. '.join(entry.details)}."
        for entry in report.entries
        if entry.access_status is AccessStatus.ROBOTS_DISALLOWED
    ]
    below = [*articles, *robots, *(line for lines in warned.values() for line in lines), *footer]
    if report.unverified:
        below.append(
            f"{len(report.unverified)} UNVERIFIED card(s) are in the bundle's own section, "
            '"UNVERIFIED — not finished cards", and count toward nothing.'
        )
    if files.bundle is not None and files.manifest is not None:
        below += [f"Bundle: {files.bundle}", f"Manifest: {files.manifest}"]
    below += [f"Report: {files.report}", _cost_line(report)]
    refused = sum(
        1
        for entry in report.entries
        if entry.status is BatchEntryStatus.FAILED and _MISSING_FIXTURE_CODE in entry.reasons
    )
    if replay_is_the_default and refused:
        below.append(_refused_under_the_default(refused))
    return TableSpec(
        columns=columns,
        rows=rows,
        title=_title(report, heading),
        caption=None if articles else f"Stopped: {_STOP_WORDS[report.stop_reason]}.",
        lines_below=below,
    )


def _warning_lines(entry: BatchEntry) -> list[str]:
    """The card's rank and title, then a line for each of its warnings; nothing when it has none."""
    warnings = card_warnings(entry.result) if entry.result is not None else ()
    if not warnings:
        return []
    return [
        f"Check card {entry.rank}, \u201c{on_one_line(entry.title)}\u201d:",
        *(f"  {warning.label}: {warning.words}" for warning in warnings),
    ]


def _cost_line(report: BatchReport) -> str:
    """`Model cost:` and the cuts' cost, then the whole command's too when the two print differently.

    Both figures are the report's (v1-e08-t22). They are compared as printed, so a whole command that
    spent what its cuts did, summed in another order, keeps the line as it was; so does one whose cost
    is unknown. The PM's wording (2026-11-14).
    """
    cuts = _cost(report.cost_usd)
    if report.command_cost_usd is None or _cost(report.command_cost_usd) == cuts:
        return f"Model cost: {cuts}"
    return (
        f"Model cost: {cuts} for the cuts, {_cost(report.command_cost_usd)} for the whole command "
        "(the --max-cost limit counts the whole command)"
    )


def _refused_under_the_default(count: int) -> str:
    """The table's last line when `count` results were refused under the replay default (`v1-e06-t09`).

    The PM's wording (ruling of 2026-11-14), one result in the singular. Printed to the terminal only:
    `--json` and the report carry each refusal's own message, which names live mode, and no key.
    """
    refused = "1 result was refused" if count == 1 else f"{count} results were refused"
    return (
        f"{refused} because replay is the default. For real model calls, export DEBATE_MODEL_MODE=live "
        '(see "Real model calls" in docs/guides/daily-digests.md).'
    )


def report_failure(report: BatchReport, payload: dict[str, JsonValue], exit_code: ExitCode) -> CommandFailure:
    """The failure a batch short of N reports (8 or 9), carrying the whole result as its details."""
    verified = f"{len(report.verified)} of {report.wanted} cards VERIFIED"
    if exit_code is ExitCode.BUDGET_EXCEEDED:
        return CommandFailure(
            code=BUDGET_EXCEEDED_CODE,
            message=f"{verified}: the budget guard refused a model call, so the run stopped",
            exit_code=exit_code,
            details=payload,
            panel_details={"stop_reason": report.stop_reason.value, "cost_usd": report.cost_usd},
            hint="The cards already cut are in the bundle. A higher --max-cost, or another day, may "
            "finish it.",
        )
    return CommandFailure(
        code=AUTO_CUT_SHORT_CODE,
        message=f"{verified}: {_STOP_WORDS[report.stop_reason]}",
        exit_code=exit_code,
        details=payload,
        panel_details={"stop_reason": report.stop_reason.value, "cost_usd": report.cost_usd},
        hint="Try a broader query, a larger --max-results, or cut a paywalled source from your own copy "
        "with fetch --paste and cut --from-paste.",
    )
