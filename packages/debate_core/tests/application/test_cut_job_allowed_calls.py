"""What of a web cut may be sent to Anthropic, checked on each call (`v1-e42-t14`)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import pytest
from pydantic import BaseModel

from debate_core.application.cut_jobs.allowed_calls import CardPromptsOnly
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import REPAIR_PROMPT_ID
from debate_core.domain.model_contracts import ModelPrompt, TaskClass
from debate_core.testing.fakes.model_router import ScriptedModelRouter


class Answer(BaseModel):
    value: int = 1


def a_prompt(prompt_id: str) -> ModelPrompt:
    return ModelPrompt(prompt_id=prompt_id, prompt_version="1.0.0", variables={})


def a_repair_of(prompt_id: str) -> ModelPrompt:
    return ModelPrompt(
        prompt_id=REPAIR_PROMPT_ID, prompt_version="1.0.0", variables={"failed_prompt": f"{prompt_id}@1.0.0"}
    )


@pytest.mark.parametrize("prompt_id", ["card.select", "card.markup", "card.mark_again"])
@pytest.mark.parametrize("prompt_of", [a_prompt, a_repair_of], ids=["asked", "repaired"])
def test_a_card_prompt_of_a_cut_job_is_sent_on(
    prompt_of: Callable[[str], ModelPrompt], prompt_id: str
) -> None:
    router = ScriptedModelRouter()
    router.enqueue({"value": 2})

    answered = asyncio.run(
        CardPromptsOnly(router).generate_structured(TaskClass.COMPLEX_REASONING, prompt_of(prompt_id), Answer)
    )

    assert answered.output == Answer(value=2)


@pytest.mark.parametrize("prompt_id", ["search.claim", "card.extend", "landscape.classify"])
@pytest.mark.parametrize("prompt_of", [a_prompt, a_repair_of], ids=["asked", "repaired"])
def test_no_other_call_of_a_cut_job_is_sent_to_anthropic(
    prompt_of: Callable[[str], ModelPrompt], prompt_id: str
) -> None:
    router = ScriptedModelRouter()
    router.enqueue({"value": 2})

    with pytest.raises(ConfigurationError, match=prompt_id):
        asyncio.run(
            CardPromptsOnly(router).generate_structured(
                TaskClass.COMPLEX_REASONING, prompt_of(prompt_id), Answer
            )
        )

    assert router.calls == []


def test_a_cut_job_embeds_and_ranks_nothing_at_anthropic() -> None:
    allowed = CardPromptsOnly(ScriptedModelRouter())

    with pytest.raises(ConfigurationError, match="embed"):
        asyncio.run(allowed.embed(["a"]))
    with pytest.raises(ConfigurationError, match="rerank"):
        asyncio.run(allowed.rerank("a", ["b"]))
