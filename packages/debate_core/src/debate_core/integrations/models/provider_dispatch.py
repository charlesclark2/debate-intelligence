"""`ProviderDispatchRouter`: one `ModelRouter` over several providers, each call sent by its route.

A routing file may route its generative classes to Claude Platform on AWS or the first-party Claude API
while embeddings and rerank stay on Bedrock (v1-e05-t23).
:func:`~debate_core.integrations.models.factory.build_model_router` builds one real router per
provider the file names and puts this in front of them, inside the usage recorder and the budget
guard, so those wrap every provider's calls as they wrap Bedrock's::

    RecordReplayModelRouter( BudgetGuard( UsageRecordingRouter(
        ProviderDispatchRouter( Bedrock, Claude ) ) ) )

It reads nothing but the policy's provider for each task class. Which model, region and parameters a call
takes is still each router's own resolution of the same policy, so a stand-in route (v1-e32-t43) carries
its provider with it. This module imports no SDK: the routers are handed in.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from pydantic import BaseModel

from debate_core.application.ports.model_router import ModelRouter
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelResponse,
    RerankResponse,
    TaskClass,
)
from debate_core.integrations.models.routing_policy import RoutingPolicy

__all__ = ["ProviderDispatchRouter"]


class ProviderDispatchRouter:
    """Sends each call to the router of the provider its task class's route names.

    `routers` must hold a router for every provider `policy` routes to; one it lacks is refused here,
    before any call. A task class the policy does not route is refused by the policy, as every router
    refuses it, and never sent to another class's provider.
    """

    def __init__(self, policy: RoutingPolicy, routers: Mapping[ModelProvider, ModelRouter]) -> None:
        missing = sorted(provider.value for provider in policy.providers - routers.keys())
        if missing:
            raise ValueError(
                f"no router for provider {', '.join(missing)}, which the routing policy routes to"
            )
        self._policy = policy
        self._routers = dict(routers)

    def router_for(self, task_class: TaskClass) -> ModelRouter:
        """The router a call of `task_class` goes to."""
        return self._routers[self._policy.route_for(task_class).provider]

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        return await self.router_for(task_class).generate_structured(task_class, prompt, schema, params)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self.router_for(TaskClass.EMBEDDINGS).embed(texts)

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self.router_for(TaskClass.RERANK).rerank(query, documents)
