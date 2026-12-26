"""Which company runs the AI that cuts a student's card, and so holds what it is sent (`v1-e42-t04`).

The data-use policy's E42 gate (item 6) has the page say where the student's sentence and the article go
and how long they may be kept. The answer follows the route in force and is never a fixed sentence
(ADR-0023, amended 2026-12-26): Amazon Bedrock keeps nothing, and Anthropic's own service keeps what it is
sent for up to 30 days, or longer when its safety checks flag it.
"""

from __future__ import annotations

from collections.abc import Collection
from enum import StrEnum
from typing import Final

from debate_core.domain.model_contracts import ModelProvider

__all__ = ["ModelCompany", "company_holding"]


class ModelCompany(StrEnum):
    """Who is sent the text. Values are stable: a job's record holds one."""

    AMAZON = "amazon"
    ANTHROPIC = "anthropic"


_COMPANIES: Final = {
    ModelProvider.BEDROCK: ModelCompany.AMAZON,
    ModelProvider.CLAUDE_PLATFORM_AWS: ModelCompany.ANTHROPIC,
    ModelProvider.ANTHROPIC_API: ModelCompany.ANTHROPIC,
}


def company_holding(providers: Collection[ModelProvider]) -> ModelCompany:
    """The company to name for a cut whose calls go to `providers`: Anthropic if any of them is its own.

    A provider that is not in the table is refused, so a new one can never be described as Amazon.
    """
    companies = {_COMPANIES.get(provider) for provider in providers}
    if not companies or None in companies:
        raise ValueError("no company is written down for a provider a web cut is routed to")
    return ModelCompany.ANTHROPIC if ModelCompany.ANTHROPIC in companies else ModelCompany.AMAZON
