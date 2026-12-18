"""Claim reading: the one sentence a coach writes, turned into the queries a search asks (v1-e08-t31).

`debate-research find "<sentence>" --topic <id>` starts here. The coach writes what a card should prove
("autonomous weapons lower the threshold for war"); :class:`ClaimReader` sends it, with the topic and
the taxonomy's arguments for that topic, to `search.claim` (:data:`CLAIM_PROMPT_ID`) through the
:class:`~debate_core.application.structured_output.StructuredOutputGuard` on the `high_volume` route,
and answers a :class:`ClaimReading`:

* **2 to 4 search queries** (:data:`MIN_CLAIM_QUERIES`, :data:`MAX_CLAIM_QUERIES`), which the federated
  search asks in place of the sentence
  (:attr:`~debate_core.application.federated_search_types.SearchRequest.queries`). Each is held to what
  `search.expand`'s are (:func:`~debate_core.application.query_expansion.query_text_problems`): one line,
  at most twelve words, no link; and no two may be the same query.
* **The argument and need the sentence is part of, where one fits**, as taxonomy ids. Only the
  arguments of the topic's event are offered (an LD topic's for an LD topic), with their needs; one the
  model names must be among them, with a need of its own family, or neither is named. They are told to
  the coach, so he sees how the sentence was read. They do not change what is searched, and a card is
  never cut for them: every card of a find is cut for the coach's sentence itself. They are kept for
  cutting by argument type once v1-e09-t17 wires one.

An answer that breaks any of this is repaired once and then refused, as every structured answer is.

## Failing open

A reading writes no evidence (`fail_closed=False`), and a find without one is still a find. So a
refused answer, a model that cannot be asked, a call nobody recorded, and a call the budget guard
refuses (over `--max-cost` or unpriced) all give the **sentence alone** as the one query and no argument,
with a :attr:`ClaimReading.warning` saying why, which the command prints. A configuration error is not
caught: a prompt that is not registered is a broken build, not a missing answer. A budget refusal here
refuses nothing else: whatever call the command makes next is put to the guard in its turn.

## What it never holds

Evidence text. The prompt is told the coach's own sentence, the topic's words and the taxonomy's ids,
labels and need descriptions; the answer holds query strings and two ids.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Annotated, Final

from pydantic import Field, StringConstraints

from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.errors import DomainError, OutputProblem, error_code_of
from debate_core.application.model_errors import ModelOutputError, ValidationPolicy
from debate_core.application.query_expansion import query_text_problems
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain.argument_taxonomy import Argument, ArgumentTaxonomy
from debate_core.domain.base import DomainModel, NonEmptyText
from debate_core.domain.model_contracts import ModelPrompt, TaskClass
from debate_core.domain.provenance import GeneratedArtifactMetadata

__all__ = [
    "CLAIM_POLICY",
    "CLAIM_PROMPT_ID",
    "CLAIM_PROMPT_VERSION",
    "CLAIM_TASK_CLASS",
    "MAX_CLAIM_QUERIES",
    "MIN_CLAIM_QUERIES",
    "ClaimAnswer",
    "ClaimReader",
    "ClaimReading",
    "claim_problems",
    "offered_arguments",
]

logger = logging.getLogger(__name__)

CLAIM_PROMPT_ID: Final = "search.claim"
"""The registered prompt a find reads its sentence with (`prompts/search/claim.md`)."""

CLAIM_PROMPT_VERSION: Final = "1.0.0"
"""The version of :data:`CLAIM_PROMPT_ID` the reader sends, the one `config/promoted.yaml` promotes."""

CLAIM_TASK_CLASS: Final = TaskClass.HIGH_VOLUME
"""The task class the prompt declares and is routed as: a short, cheap call."""

CLAIM_POLICY: Final = ValidationPolicy(fail_closed=False)
"""A reading writes no evidence, so a refused answer falls back to the sentence alone."""

MIN_CLAIM_QUERIES: Final = 2
MAX_CLAIM_QUERIES: Final = 4
"""How many queries a reading gives: the spec's two to four."""


ClaimQuery = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
"""One query of a reading: a search engine query of a few words, as long as `search.expand`'s may be."""


class ClaimAnswer(DomainModel):
    """`search.claim`'s output schema: the sentence's queries, and its argument and need, or neither."""

    queries: tuple[ClaimQuery, ...] = Field(
        max_length=MAX_CLAIM_QUERIES, description="Search engine queries of a few words each."
    )
    argument: NonEmptyText | None = Field(
        default=None, max_length=80, description="The id of the listed argument the sentence is part of."
    )
    need: NonEmptyText | None = Field(
        default=None, max_length=80, description="The id of that argument's need the sentence is for."
    )


@dataclass(frozen=True, slots=True)
class ClaimReading:
    """How a find read its sentence: the queries to ask, and the argument and need, when one fits."""

    sentence: str
    """The coach's sentence, as typed: what every card is cut for."""
    queries: tuple[str, ...]
    """What the search asks: the model's queries, or the sentence alone when the reading fell open."""
    argument: str | None = None
    """The argument's taxonomy id, or None."""
    need: str | None = None
    """The need's taxonomy id within that argument's family, or None."""
    warning: str | None = None
    """Why the reading fell open to the sentence alone; None when the model's reading is used."""
    model: GeneratedArtifactMetadata | None = None
    """The call that read it, when one did."""

    @property
    def fell_open(self) -> bool:
        """Whether the search asks the sentence alone because no reading could be used."""
        return self.warning is not None


def offered_arguments(taxonomy: ArgumentTaxonomy, topic_id: str) -> tuple[Argument, ...]:
    """The arguments a reading on `topic_id` may name: those read in its preset's event, or every
    argument for a topic with no preset (one only a feed file names, v1-e08-t13)."""
    preset = taxonomy.find_topic(topic_id)
    if preset is None:
        return taxonomy.arguments
    return tuple(argument for argument in taxonomy.arguments if preset.format in argument.formats)


def _same_query(text: str) -> str:
    return " ".join(text.casefold().split())


def claim_problems(
    answer: ClaimAnswer, *, taxonomy: ArgumentTaxonomy, offered: Sequence[Argument]
) -> list[OutputProblem]:
    """What a schema-valid answer must also satisfy before any of it is used. Never quotes the answer."""
    problems: list[OutputProblem] = []
    if len(answer.queries) < MIN_CLAIM_QUERIES:
        problems.append(
            OutputProblem(
                loc=("queries",),
                type="too_few_queries",
                msg=f"at least {MIN_CLAIM_QUERIES} queries were asked for",
            )
        )
    seen: set[str] = set()
    for index, query in enumerate(answer.queries):
        where = ("queries", index)
        problems += query_text_problems(query, where)
        if _same_query(query) in seen:
            problems.append(OutputProblem(loc=where, type="repeated_query", msg="each query differs"))
        seen.add(_same_query(query))
    if (answer.argument is None) != (answer.need is None):
        problems.append(
            OutputProblem(
                loc=("argument",),
                type="half_a_pair",
                msg="an argument and a need are named together or not at all",
            )
        )
        return problems
    if answer.argument is None or answer.need is None:
        return problems
    argument = _offered(taxonomy, offered, answer.argument)
    if argument is None:
        problems.append(
            OutputProblem(loc=("argument",), type="not_listed", msg="the argument is one of the listed ids")
        )
    elif taxonomy.find_need(argument, answer.need) is None:
        problems.append(
            OutputProblem(
                loc=("need",), type="not_listed", msg="the need is one of that argument's listed ids"
            )
        )
    return problems


def _offered(taxonomy: ArgumentTaxonomy, offered: Sequence[Argument], name: str) -> Argument | None:
    argument = taxonomy.find_argument(name)
    return argument if argument is not None and argument in offered else None


class ClaimReader:
    """Reads a find's sentence through `search.claim`; see the module docstring."""

    def __init__(
        self,
        taxonomy: ArgumentTaxonomy,
        *,
        guard: StructuredOutputGuard | None,
        prompt_version: str = CLAIM_PROMPT_VERSION,
    ) -> None:
        """`guard` is what the sentence is read through; without one, every reading falls open."""
        self._taxonomy = taxonomy
        self._guard = guard
        self._prompt_version = prompt_version

    def __repr__(self) -> str:
        return f"ClaimReader(taxonomy_version={self._taxonomy.taxonomy_version!r})"

    async def read(self, sentence: str, *, topic_id: str) -> ClaimReading:
        """The sentence's reading on `topic_id`, or the sentence alone with a warning saying why."""
        sentence = " ".join(sentence.split())
        if not sentence:
            raise ValueError("a find reads a sentence, and was given none")
        if self._guard is None:
            return _fell_open(sentence, "search.claim is not configured", code=None)
        offered = offered_arguments(self._taxonomy, topic_id)
        preset = self._taxonomy.find_topic(topic_id)
        prompt = ModelPrompt(
            prompt_id=CLAIM_PROMPT_ID,
            prompt_version=self._prompt_version,
            variables={
                "sentence": sentence,
                "topic": preset.variables["topic"] if preset is not None else topic_id,
                "arguments": self._listed(offered),
                "min_queries": MIN_CLAIM_QUERIES,
                "max_queries": MAX_CLAIM_QUERIES,
            },
        )
        try:
            result = await self._guard.generate(
                CLAIM_TASK_CLASS,
                prompt,
                ClaimAnswer,
                policy=CLAIM_POLICY,
                check=lambda answer: claim_problems(answer, taxonomy=self._taxonomy, offered=offered),
            )
        except ConfigurationError:
            raise
        except ModelOutputError as refused:
            return _fell_open(
                sentence, "the model's reading did not validate after one repair", code=error_code_of(refused)
            )
        except (BudgetExceededError, UnpricedModelError) as refused:
            return _fell_open(sentence, "the budget guard refused the reading", code=error_code_of(refused))
        except DomainError as unavailable:
            return _fell_open(sentence, "the model could not be asked", code=error_code_of(unavailable))
        answer = result.output
        argument = need = None
        if answer.argument is not None and answer.need is not None:
            found = _offered(self._taxonomy, offered, answer.argument)
            assert found is not None  # claim_problems refused any other answer
            found_need = self._taxonomy.find_need(found, answer.need)
            assert found_need is not None
            argument, need = found.id, found_need.id
        return ClaimReading(
            sentence=sentence,
            queries=tuple(" ".join(query.split()) for query in answer.queries),
            argument=argument,
            need=need,
            model=result.metadata,
        )

    def _listed(self, offered: Sequence[Argument]) -> str:
        """Each offered argument on a line of its own, its id, label and kind, then a line for each of
        its family's needs, its id and description."""
        lines: list[str] = []
        for argument in offered:
            lines.append(f"- {argument.id}: {argument.label} ({argument.kind.value})")
            lines += [
                f"  - {need.id}: {need.description}" for need in self._taxonomy.family_of(argument).needs
            ]
        return "\n".join(lines)


def _fell_open(sentence: str, reason: str, *, code: str | None) -> ClaimReading:
    warning = f"{reason}; searched the sentence alone" + (f" ({code})" if code else "")
    logger.warning("claim reading fell open to the sentence alone", extra={"error_code": code})
    return ClaimReading(sentence=sentence, queries=(sentence,), warning=warning)
