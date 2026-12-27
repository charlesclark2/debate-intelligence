"""How `usage --month` shows the month so far, and the warnings near a limit (`v1-e05-t27`).

The figures are :mod:`debate_core.application.month_spending`'s; this is the words and the `--json` shape.
A part that was not read shows `not read` and why, in the text, and `null` with `not_read` in `--json`:
never a zero.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from debate_cli.output import JsonValue
from debate_core.application.budget import BUDGET_MONTH_ZONE
from debate_core.application.month_spending import (
    AwsBill,
    ModelMonth,
    MonthNotice,
    MonthSpending,
    Unread,
)

__all__ = ["LimitOverride", "month_notice_line", "month_payload", "month_text", "month_warning"]

_NAME_WIDTH: Final = 42
_AMOUNT_WIDTH: Final = 18


@dataclass(frozen=True, slots=True)
class LimitOverride:
    """One spending limit set for this command instead of the environment's own."""

    setting: str
    value_usd: float | None
    source: str
    """Where it came from, as `config show` says it: `env:DEBATE_MODELS__BUDGET_USD_DAILY`."""
    normally_usd: float | None


def month_notice_line(notice: MonthNotice) -> str:
    """The stderr line after a command that made a paid call."""
    return (
        f"warning: {notice.environment}'s command line has spent ${notice.spent_usd:.2f} on models this"
        f" month, past {notice.percent}% of its ${notice.limit_usd:.2f}. `debate-research usage --month`"
        " shows the whole platform's."
    )


def month_warning(spending: MonthSpending) -> str | None:
    """The report's own stderr line, past 75% or 90% of the $400."""
    percent = spending.notice_percent
    if percent is None:
        return None
    return (
        f"warning: the platform has spent {_floor(spending)}${spending.total_usd:.2f} this month,"
        f" past {percent}% of its ${spending.limit_usd:.2f}."
    )


def month_payload(spending: MonthSpending, overrides: Sequence[LimitOverride]) -> dict[str, JsonValue]:
    """The `--json` data of `usage --month`."""
    hosting = spending.hosting.read
    bill = hosting if isinstance(hosting, AwsBill) else None
    return {
        "month": spending.month.isoformat(),
        "zone": BUDGET_MONTH_ZONE.key,
        "complete": spending.complete,
        "total_usd": spending.total_usd,
        "limit_usd": spending.limit_usd,
        "warning_percent": spending.notice_percent,
        "command_line": [
            {
                "environment": part.environment,
                "share_usd": part.share_usd,
                "bedrock_usd": part.read.bedrock_usd if isinstance(part.read, ModelMonth) else None,
                "claude_api_usd": part.read.claude_api_usd if isinstance(part.read, ModelMonth) else None,
                "unpriced_calls": part.read.unpriced_calls if isinstance(part.read, ModelMonth) else None,
                "not_read": _why(part.read),
            }
            for part in spending.command_line
        ],
        "web_cuts": [
            {
                "environment": part.environment,
                "share_usd": part.share_usd,
                "spent_usd": None if isinstance(part.read, Unread) else part.read,
                "anthropic_usd": None if isinstance(part.read, Unread) else part.anthropic_usd,
                "not_read": _why(part.read),
            }
            for part in spending.web_cuts
        ],
        "hosting": {
            "share_usd": spending.hosting.share_usd,
            "tagged_usd": bill.hosting_tagged_usd if bill else None,
            "fargate_matched_not_proved_usd": bill.hosting_fargate_usd if bill else None,
            "not_read": _why(hosting),
        },
        "aws_models": {
            "billed_usd": bill.models_usd if bill else None,
            "logged_usd": spending.logged_on_aws_usd,
            "billed_above_logged_usd": spending.billed_above_logged_usd,
        },
        "other_aws_not_in_total": (
            [{"service": service, "usd": usd} for service, usd in bill.others] if bill else None
        ),
        "overrides": [
            {
                "setting": override.setting,
                "usd": override.value_usd,
                "source": override.source,
                "normally_usd": override.normally_usd,
            }
            for override in overrides
        ],
    }


def month_text(spending: MonthSpending, overrides: Sequence[LimitOverride]) -> str:
    """The report as a person reads it."""
    lines = [
        f"Spending in {spending.month.isoformat()} so far ({BUDGET_MONTH_ZONE.key}), USD",
        "",
        _row("", "Spent", "Share"),
    ]
    for part in spending.command_line:
        name = f"{part.environment.capitalize()}, command line"
        lines += _part(
            name, part.read.spent_usd if isinstance(part.read, ModelMonth) else part.read, part.share_usd
        )
        if isinstance(part.read, ModelMonth):
            lines.append(_row("  Bedrock", _usd(part.read.bedrock_usd)))
            lines.append(_row("  Claude API, our estimate", _usd(part.read.claude_api_usd)))
            if part.read.unpriced_calls:
                lines.append(f"  {part.read.unpriced_calls} call(s) had no known price: not in the figure")
    for part in spending.web_cuts:
        lines += _part(f"Web cuts, {part.environment}", part.read, part.share_usd)
        if part.anthropic_usd:
            lines.append(_row("  Claude API, our estimate", _usd(part.anthropic_usd)))
    lines += _hosting(spending)
    percent = f"{100 * spending.total_usd / spending.limit_usd:.0f}%"
    lines.append(
        f"{_row('Total', _floor(spending) + _usd(spending.total_usd), _usd(spending.limit_usd))}   {percent}"
        + _incomplete(spending)
    )
    lines += _notes(spending, overrides)
    return "\n".join(lines)


def _hosting(spending: MonthSpending) -> list[str]:
    read = spending.hosting.read
    if isinstance(read, Unread):
        return _part("AWS hosting", read, spending.hosting.share_usd)
    above = spending.billed_above_logged_usd or 0.0
    return [
        *_part("AWS hosting", read.hosting_tagged_usd + read.hosting_fargate_usd, spending.hosting.share_usd),
        _row("  Tagged as ours", _usd(read.hosting_tagged_usd)),
        _row("  Fargate, matched and not proved", _usd(read.hosting_fargate_usd)),
        _row("AWS model charges above what we logged", _usd(above)),
    ]


def _notes(spending: MonthSpending, overrides: Sequence[LimitOverride]) -> list[str]:
    lines: list[str] = []
    bill = spending.hosting.read
    if isinstance(bill, AwsBill):
        lines += [
            "",
            f"AWS billed {_usd(bill.models_usd)} for models; we logged {_usd(spending.logged_on_aws_usd)} on"
            " Bedrock, web cuts on Bedrock included. The higher one counts.",
            "The Fargate charge carries no tag. It is matched to our weekly cloud run by its usage type, not"
            " proved by a tag: another project using ARM Fargate in us-east-1 would be counted here.",
        ]
        if bill.others:
            lines += ["", "Other AWS charges, not in the total. Some of it could be ours:"]
            lines += [_row(f"  {service}", _usd(usd)) for service, usd in bill.others]
    if overrides:
        lines.append("")
    for override in overrides:
        value = "none" if override.value_usd is None else _usd(override.value_usd)
        normally = "" if override.normally_usd is None else f" (normally {_usd(override.normally_usd)})"
        lines.append(f"Override set now: {override.setting} = {value}{normally}, from {override.source}")
    return lines


def _part(name: str, read: float | Unread, share_usd: float) -> list[str]:
    if not isinstance(read, Unread):
        return [_row(name, _usd(read), _usd(share_usd))]
    cure = f". To read it: {read.cure}" if read.cure else ""
    return [_row(name, "not read", _usd(share_usd)), f"  {read.reason}{cure}"]


def _incomplete(spending: MonthSpending) -> str:
    if spending.complete:
        return ""
    why: list[str] = []
    if spending.parts_not_read:
        why.append(f"{spending.parts_not_read} part(s) not read")
    if spending.unpriced_calls:
        why.append(f"{spending.unpriced_calls} call(s) with no known price")
    return "   INCOMPLETE: " + ", ".join(why)


def _floor(spending: MonthSpending) -> str:
    return "" if spending.complete else "at least "


def _why(read: object) -> JsonValue:
    return {"reason": read.reason, "cure": read.cure} if isinstance(read, Unread) else None


def _row(name: str, spent: str, share: str = "") -> str:
    return f"{name:<{_NAME_WIDTH}}{spent:>{_AMOUNT_WIDTH}}{share:>10}".rstrip()


def _usd(usd: float) -> str:
    return f"{usd:.2f}"
