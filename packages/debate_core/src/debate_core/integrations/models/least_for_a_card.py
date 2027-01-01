"""The least a card's model calls need of a cut's own limit, whatever its article (`v1-e42-t34`).

A web cut from a sentence goes on past an article too long for what is left of its $0.75. It stops once less
is left than this, because no article could then give a card. The budget guard lets a call go out when what
was spent and the most that call may cost both fit in the limit. So a card needs, at each of its calls:

* what its earlier calls cost at the least: the wording of each, measured by `v1-e42-t25`, and no answer;
* the most this call may cost with no article in it: the bound of its wording, and its route's longest
  answer.

The largest of those sums is the least a card needs. It is worked out from the routes, the prices and the
bounds the guard itself uses, so it moves with them.

**It is a floor, not an estimate.** An article of 2,500 characters needs about $0.003 more. Money between the
two buys one more article, whose call the guard may refuse. That costs nothing.

**The credentials' call is counted** when a cut asks it (`v1-e42-t10`), although a card whose call no longer
fits is still given, with the cite its article states. At today's prices it asks for far less than the calls
before it.
"""

from __future__ import annotations

from typing import Final

from debate_core.application.card_selection import (
    CARD_MARKUP_VERSION,
    CARD_SELECT_VERSION,
    SELECTION_TASK_CLASS,
)
from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID, CITE_CHOOSE_TASK_CLASS
from debate_core.domain.model_contracts import ModelPrompt
from debate_core.evidence.selection_contract import CARD_MARKUP_PROMPT_ID, CARD_SELECT_PROMPT_ID
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import ModelPricing
from debate_core.integrations.models.usage_router import RoutePricing

__all__ = ["least_for_a_card"]

_SELECT_WORDING_TOKENS: Final = 2_172
_MARKUP_WORDING_TOKENS: Final = 2_018
"""What each card call uses before any article, as `v1-e42-t25` measured it over 1,068 saved calls."""


def least_for_a_card(
    policy: RoutingPolicy, pricing: ModelPricing, *, cite_version: str | None
) -> float | None:
    """The least a card needs, in USD; None when one of its calls has no price.

    `cite_version` is the `cite.choose` a cut asks for the author's credentials, or None when it asks none.
    """
    calls = [
        (SELECTION_TASK_CLASS, CARD_SELECT_PROMPT_ID, CARD_SELECT_VERSION, _SELECT_WORDING_TOKENS),
        (SELECTION_TASK_CLASS, CARD_MARKUP_PROMPT_ID, CARD_MARKUP_VERSION, _MARKUP_WORDING_TOKENS),
    ]
    if cite_version is not None:
        calls.append((CITE_CHOOSE_TASK_CLASS, CITE_CHOOSE_PROMPT_ID, cite_version, 0))
    guards = RoutePricing(policy, pricing)
    least = spent = 0.0
    for task_class, prompt_id, version, wording_tokens in calls:
        empty = ModelPrompt(prompt_id=prompt_id, prompt_version=version, variables={})
        most = guards.structured_ceiling(task_class, empty, None)
        cost = pricing.structured_cost(most.model_id, wording_tokens, 0)
        if most.usd is None or cost is None:
            return None
        least = max(least, spent + most.usd)
        spent += cost
    return least
