"""SKELETON: the eval report's API, for the red run (v1-e09-t03)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from tests.evals.card_spans.metrics import CaseCounts

REPORT_FORMAT: Final = "card-span-eval-report/1"


@dataclass(frozen=True)
class CardResult:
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


@dataclass(frozen=True)
class RunInfo:
    mode: str
    split: str
    split_digest: str
    route_name: str
    route: Mapping[str, Any]
    prompts: Sequence[Mapping[str, str]]
    answered_by: Sequence[str]
    date: str
    commit: str


def aggregate(results: Sequence[CardResult]) -> dict[str, Any]:
    return {}


def build_report(results: Sequence[CardResult], run: RunInfo) -> dict[str, Any]:
    return {"unsupported_text_rate": 0.0}


def render_markdown(report: Mapping[str, Any]) -> str:
    return ""


def exit_status(report: Mapping[str, Any]) -> int:
    return 0


def report_stem(prompts: Sequence[Mapping[str, str]], model_id: str, split: str) -> str:
    return ""


def measurements(report: Mapping[str, Any]) -> dict[str, Any]:
    return dict(report)
