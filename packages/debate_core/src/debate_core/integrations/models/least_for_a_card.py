from __future__ import annotations

from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import ModelPricing

__all__ = ["least_for_a_card"]


def least_for_a_card(policy: RoutingPolicy, pricing: ModelPricing, *, cite_version: str | None) -> float | None:
    return 0.0
