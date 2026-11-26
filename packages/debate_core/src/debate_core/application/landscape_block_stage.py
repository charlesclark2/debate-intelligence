"""The block stage: asking a model about the cards a block leaves for review, from its tags (`v1-e32-t66`).

:mod:`~debate_core.arguments.landscape.blocks` builds the blocks and what each sends. This stage asks
`landscape.classify_block` about them in the calls of
:func:`~debate_core.arguments.landscape.blocks.block_calls`, in `landscape.classify_position` 1.3.1's stanced
answer schema (:class:`~debate_core.domain.landscape_classification.ModelStancedPositionAnswers`), through the
same :class:`~debate_core.application.structured_output.StructuredOutputGuard`, task class and policy as the
per-card stage, each call filed under the caselist
(:func:`~debate_core.application.cassette_filing.filed_under`).

Each answer is judged as the per-card stage judges one
(:func:`~debate_core.arguments.landscape.model_stage.judge`): an unknown position id, no position, or a
rationale repeating twelve or more consecutive words of a tag the call sent places nothing, and the card stays
in the review queue. A card the block does not settle is answered null or under the review threshold, as
1.3.1's prompt asks (the PM's ruling 2), and goes to the queue either way.

Its outcome is the per-card stage's
:class:`~debate_core.application.landscape_model_stage.ModelStageOutcome`, its results keyed by
:func:`~debate_core.arguments.landscape.blocks.block_card_fingerprint`, so the evaluation scores it as it
scores the per-card stage. A call answered badly twice is refused card by card; a provider
error stops the stage with what was answered kept. A call the budget guard refuses
(:class:`~debate_core.application.budget.BudgetExceededError`) is never made, and the error ends the run: the
operator's `--max-cost` is where a round stops.

Not wired into `landscape report`: the PM's ruling of 2026-11-25 keeps it to the evaluation until a round
meets the bar on the first sample.
"""

from __future__ import annotations

import logging
from collections import Counter
from collections.abc import Sequence
from typing import Final

from debate_core.application.cassette_filing import filed_under
from debate_core.application.errors import OutputProblem, ProviderError
from debate_core.application.landscape_model_stage import (
    CLASSIFICATION_POLICY,
    CLASSIFICATION_TASK_CLASS,
    BatchRecord,
    ModelStageOutcome,
)
from debate_core.application.model_errors import ModelOutputError
from debate_core.application.ports.classification_store import NO_MODEL
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.arguments.landscape.blocks import (
    BLOCK_BATCH_SIZE,
    Block,
    BlockCall,
    block_calls,
    block_card_fingerprint,
    block_prompt_variables,
)
from debate_core.arguments.landscape.model_stage import (
    ModelCandidate,
    ModelItem,
    Refusal,
    answer_problems,
    item_label,
    judge,
    refusal,
    refusal_reason,
)
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_classification import ClassificationResult, ModelStancedPositionAnswers
from debate_core.domain.model_contracts import ModelPrompt

__all__ = [
    "CLASSIFY_BLOCK_PROMPT_ID",
    "CLASSIFY_BLOCK_VERSION",
    "BlockClassificationStage",
    "block_candidate",
]

logger = logging.getLogger(__name__)

CLASSIFY_BLOCK_PROMPT_ID: Final = "landscape.classify_block"
"""The registered prompt the block stage runs (`prompts/landscape/classify_block.md`)."""

CLASSIFY_BLOCK_VERSION: Final = "1.0.0"
"""The version of :data:`CLASSIFY_BLOCK_PROMPT_ID` the stage runs unless it is built with another."""


def block_candidate(block: Block, index: int) -> ModelCandidate:
    """`block`'s card at `index` as an answer is judged against: its headings and tag as sent, keyed by its
    place in the block. No source digest or paragraph is sent with it; they only name it."""
    card = block.cards[index]
    source, _, first = card.item_id.partition(":")
    return ModelCandidate(
        fingerprint=block_card_fingerprint(block, index),
        source_sha256=source,
        first_element_index=int(first) if first.isdigit() else 0,
        headings=tuple(one for one in card.levels if one.text),
        tag=card.tag,
        short_cite=None,
        own_names=(),
    )


class BlockClassificationStage:
    """Asks the model about the cards blocks leave for review, whole blocks to a call."""

    def __init__(
        self,
        guard: StructuredOutputGuard,
        *,
        prompt_version: str = CLASSIFY_BLOCK_VERSION,
        batch_size: int = BLOCK_BATCH_SIZE,
        model_id: str = NO_MODEL,
    ) -> None:
        if batch_size < 1:
            raise ValueError(f"a call asks about at least one card; got {batch_size}")
        self._guard = guard
        self.prompt_version = prompt_version
        self._batch_size = batch_size
        self.model_id = model_id

    @property
    def prompt_id(self) -> str:
        return CLASSIFY_BLOCK_PROMPT_ID

    def calls(self, blocks: Sequence[Block]) -> list[BlockCall]:
        """The calls :meth:`run` would make for `blocks`, in order."""
        return block_calls(blocks, self._batch_size)

    async def run(self, blocks: Sequence[Block], *, taxonomy: Taxonomy, caselist: str) -> ModelStageOutcome:
        """Ask about every card `blocks` ask about, call by call; results keyed by the card's place in its
        block (:func:`~debate_core.arguments.landscape.blocks.block_card_fingerprint`)."""
        planned = self.calls(blocks)
        results: dict[str, ClassificationResult] = {}
        refused: Counter[str] = Counter()
        calls = input_tokens = output_tokens = 0
        interrupted: ProviderError | None = None
        sent_inputs: list[str] = []
        records: list[BatchRecord] = []
        asked = sum(call.size for call in planned)
        for call in planned:
            variables = block_prompt_variables(taxonomy, call)
            sent_inputs.append(str(variables["blocks"]))
            prompt = ModelPrompt(
                prompt_id=CLASSIFY_BLOCK_PROMPT_ID, prompt_version=self.prompt_version, variables=variables
            )
            items = [_item(block, index) for block, index in call.asked]
            fingerprints = tuple(item.candidate.fingerprint for item in items)
            size = len(items)
            try:
                with filed_under(caselist):
                    answered = await self._guard.generate(
                        CLASSIFICATION_TASK_CLASS,
                        prompt,
                        ModelStancedPositionAnswers,
                        policy=CLASSIFICATION_POLICY,
                        check=lambda answers, size=size: tuple(
                            OutputProblem(loc=("answers",), type=problem.type, msg=problem.msg)
                            for problem in answer_problems(answers, size)
                        ),
                    )
            except ModelOutputError as invalid:
                calls += invalid.attempts
                for fingerprint in fingerprints:
                    results[fingerprint] = refusal(
                        Refusal.BATCH_REFUSED,
                        taxonomy_version=taxonomy.taxonomy_version,
                        prompt_id=CLASSIFY_BLOCK_PROMPT_ID,
                        prompt_version=self.prompt_version,
                        model_id=invalid.model_id or self.model_id,
                    )
                refused[Refusal.BATCH_REFUSED.value] += size
                records.append(BatchRecord(fingerprints, tuple(invalid.attempt_records), refused=True))
                continue
            except ProviderError as error:
                interrupted = error
                logger.warning(
                    "landscape block stage interrupted",
                    extra={"error": type(error).__name__, "answered": len(results), "cards": asked},
                )
                break
            calls += len(answered.attempts)
            records.append(BatchRecord(fingerprints, answered.attempts))
            usage = answered.response.usage
            input_tokens += usage.input_tokens or 0
            output_tokens += usage.output_tokens or 0
            by_label = {answer.item: answer for answer in answered.output.answers}
            for number, item in enumerate(items):
                result = judge(
                    by_label[item_label(number)],
                    item,
                    taxonomy=taxonomy,
                    prompt_id=CLASSIFY_BLOCK_PROMPT_ID,
                    prompt_version=self.prompt_version,
                    model_id=answered.response.route.model_id,
                )
                results[item.candidate.fingerprint] = result
                reason = refusal_reason(result)
                if reason is not None:
                    refused[reason.value] += 1
        return ModelStageOutcome(
            results=results,
            sent=len(results) if interrupted is not None else asked,
            held_back=0,
            calls=calls,
            refused=dict(sorted(refused.items())),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            interrupted_by=interrupted,
            sent_inputs=tuple(sent_inputs),
            batches=tuple(records),
        )


def _item(block: Block, index: int) -> ModelItem:
    """A card asked about, with every tag of its block as the text its rationale must not repeat: the
    model is sent no evidence, so the block's tags are all of a card's text it could copy."""
    tags = "\n".join(card.tag for card in block.cards if card.tag)
    return ModelItem(candidate=block_candidate(block, index), excerpt=None, evidence=tags)
