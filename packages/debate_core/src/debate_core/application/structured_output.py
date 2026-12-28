"""The structured-output guard: strict validation, one repair, and a typed failure (v1-e05-t05).

Application services do not call a :class:`~debate_core.application.ports.model_router.ModelRouter`
directly for structured output. They call :meth:`StructuredOutputGuard.generate`, which sits between
them and whichever router the composition root built (Bedrock, the fixture fake, replay), and does
four things in this order:

1. **Checks the call against the prompt's registry entry** before any model call: the schema and
   the task class the call names must be the ones the prompt's front matter declares, or the call
   is refused with :class:`~debate_core.application.model_errors.PromptMismatchError` (ac6).
2. **Makes the call.** Every router validates the answer with :func:`validate_model_output`, so an
   invalid answer arrives as :class:`~debate_core.application.errors.InvalidModelOutput` carrying
   its problems and none of its values, whichever router produced it.
3. **Repairs an invalid answer exactly once** with the registered `model.repair` prompt, on the same
   task class route and parameters (ac4). Where a routing file gives the failed call's prompt a route of
   its own, the repair goes on that route too (:func:`repaired_prompt_id`, v1-e09-t16). The repair
   request carries the failed call's own prompt, rendered by the registry exactly as the call was (same
   id, version and variables, unchanged and never re-authored), followed by `model.repair`'s
   instructions with the schema and the filtered problems (the PM's review of 2026-10-24). It never
   holds anything from the answer that failed. An answer that never called the schema's tool is invalid
   output like any other and gets the same one repair (ac5). So does a schema-valid answer that the
   call's `check` refuses: the checks that need more than the schema, such as card selection offsets
   against their snapshot (v1-e05-t06-card-selection-contract). Its problems are the check's, and like
   every problem they hold no part of the answer.
4. **Raises** :class:`~debate_core.application.model_errors.ModelOutputError` with `attempts=2`
   when the repair is invalid too (ac2). There is no default, partial or best-effort result on any
   path, whatever the policy says (ac3).

A refused, throttled or unreachable model call is not invalid output: the router's error passes
through unchanged and nothing is repaired. Whether a refusal may be retried is v1-e05-t09's.

## An explanation that is only too long (v1-e09-t62)

An answer may explain itself in a field nothing scores or shows. A call that passes a
:class:`LongExplanation` has an answer kept, with no second call, when its one problem is that field's
length: the field is shortened in code and nothing else is touched. The problem hides others, because a
field that does not fit stops the schema's own checks and the call's `check`. So, before the answer is
kept, the answer with its explanation shortened must fit the schema and pass the call's `check`, and
:attr:`LongExplanation.usable` must pass the explanation whole, as the model wrote it. An answer that
fails any of them is repaired exactly as before, told of the length and nothing else, which is what it was
told before the rule and what a recorded repair was asked. The model is still sent the schema's limit.

Only this guard asks for the rule, for the length of its one router call; any other caller of a router is
refused such an answer as before. A router returns the answer with the explanation whole, so a recording
keeps the model's words, and :attr:`StructuredResult.explanation_shortened_from` says what was cut.

## Strict, for every call

:func:`validate_model_output` validates in pydantic's strict mode with extra keys forbidden, at every
depth, whatever the schema's own configuration says: `"3"` is not an integer, `3.0` is not one
either, and a key the schema does not declare is refused. The answer is validated as JSON, so a
JSON string is a valid enum member, datetime or tuple, as it is when a model sends one. The rule is
the same for every call, fail-closed or not, so no coerced object can reach a fail-closed caller by
another path (the PM's ruling of 2026-10-24).

## Logs

The guard logs the prompt id and version, the attempt number and the error count, never anything
the model said and never a problem's message.

**What a person sees** (v1-e08-t32). The CLI configures no logging handler, so Python's last-resort
handler prints each WARNING record's bare message on stderr and nothing below WARNING. Each attempt
that fails validation is :data:`FAILED_MESSAGE`, at WARNING, but its line is held until the call
ends: an answer the repair saves is one WARNING line, :data:`REPAIRED_MESSAGE`, on the repair's
attempt, and no `failed validation` line of its own. Until v1-e08-t32 the first attempt's line was
written before the repair was asked and the repair's at INFO, so a repaired answer printed only
`structured output failed validation` (the coach's first find, 2026-12-14). A repair that fails, or
a call that raises, writes today's lines: one :data:`FAILED_MESSAGE` per failed attempt.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Final, Protocol, cast

import pydantic_core
from pydantic import BaseModel, ConfigDict, ValidationError
from pydantic_core import PydanticSerializationError

from debate_core.application.errors import InvalidModelOutput, OutputProblem
from debate_core.application.model_errors import (
    MAX_REPORTED_PROBLEMS,
    MISSING_TOOL_CALL,
    NOT_JSON,
    UNDESCRIBED_OUTPUT,
    ModelOutputError,
    OutputAttempt,
    PromptMismatchError,
    ValidationPolicy,
    describe_problems,
    output_problems,
)
from debate_core.application.ports.model_router import ModelRouter
from debate_core.domain.model_contracts import (
    ModelParams,
    ModelPrompt,
    ModelResponse,
    ModelUsage,
    RenderedPrompt,
    TaskClass,
)
from debate_core.domain.prompt_spec import PromptSpec
from debate_core.domain.provenance import GeneratedArtifactMetadata
from debate_core.evidence.selection_contract import (
    CARD_MARK_AGAIN_PROMPT_ID,
    CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_AGAIN_PROMPT_ID,
    CARD_SELECT_PROMPT_ID,
)

__all__ = [
    "ASKS_AGAIN",
    "FAILED_MESSAGE",
    "REPAIRED_MESSAGE",
    "REPAIR_PROMPT_ID",
    "REPAIR_PROMPT_VERSION",
    "AttemptCheck",
    "CatalogedPrompt",
    "LongExplanation",
    "OutputCheck",
    "PromptCatalog",
    "RepairedSchema",
    "RepeatedSchema",
    "StructuredOutputGuard",
    "StructuredResult",
    "missing_tool_call",
    "repair_prompt",
    "repaired_prompt_id",
    "route_owner_id",
    "validate_model_output",
    "validate_refused_answer",
]

logger = logging.getLogger(__name__)

FAILED_MESSAGE: Final = "structured output failed validation"
"""The line for an attempt that failed validation, when the call is not saved by its repair."""

REPAIRED_MESSAGE: Final = "structured output failed validation and was repaired"
"""The one line for an answer that failed validation and that the repair saved (v1-e08-t32)."""

REPAIR_PROMPT_ID: Final = "model.repair"
"""The registered prompt a repair attempt runs (`prompts/model/repair.md`)."""

REPAIR_PROMPT_VERSION: Final = "1.0.0"
"""The version of :data:`REPAIR_PROMPT_ID` the guard runs unless it is built with another."""


class RepairedSchema(BaseModel):
    """What `model.repair`'s front matter names as its output schema: the schema of the call it repairs.

    A prompt file must name one schema, and the repair prompt answers in whichever schema the
    failed call asked for. So its file names this class, the guard checks that it does, and the
    repair call itself is made with the failed call's schema. Nothing is ever validated as this.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)


class RepeatedSchema(BaseModel):
    """What a prompt that asks another prompt's request once more names as its output schema: the schema of
    the request it carries (v1-e09-t58).

    Such a prompt answers in whichever schema the first call asked for, as `model.repair` does, and its file
    names this class for the same reason. The guard checks the schema against the first call's own entry, so
    :meth:`StructuredOutputGuard.generate` must be told that call. Nothing is ever validated as this.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)


ASKS_AGAIN: Final[Mapping[str, str]] = {
    CARD_MARK_AGAIN_PROMPT_ID: CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_AGAIN_PROMPT_ID: CARD_SELECT_PROMPT_ID,
}
"""Each prompt that asks another prompt's request once more, and that prompt: its calls and their repairs go
on that prompt's route (:func:`route_owner_id`, v1-e09-t58 and t73)."""


type AttemptCheck[OutputT: BaseModel] = Callable[[OutputT, int], Sequence[OutputProblem]]
"""An :data:`OutputCheck` also told which attempt it checks: 1 for the first answer, 2 for the repair's.

For a caller whose rule differs by attempt (v1-e09-t10: a first `card.markup` answer whose own spans
overlap is repaired, a repair answer's overlap is merged). An answer that does not fit the schema is
never checked, so after one the check is told 2, the repair's number, not 1.
"""

type OutputCheck[OutputT: BaseModel] = Callable[[OutputT], Sequence[OutputProblem]]
"""What else a schema-valid answer must satisfy: its problems, empty when it may be used.

A check sees the validated output and whatever its caller closed over (a card selection's check
holds the snapshot). Its problems are treated as validation problems: the answer is repaired once,
then refused. A problem's message must not quote the answer, as pydantic's never do.
"""


@dataclass(frozen=True, slots=True)
class LongExplanation:
    """The rule for one free-text field whose length alone does not cost an answer its repair."""

    field: str
    """The top-level field of the schema that holds the explanation."""
    shorten: Callable[[str], str | None]
    """The explanation cut to the schema's limit, or None when it cannot be: the answer is then repaired."""
    usable: Callable[[str], bool]
    """Whether the explanation, whole and as the model wrote it, passes the checks on its words."""


@dataclass(slots=True)
class _LongAnswer:
    """What the guard asks of one router call, and what :func:`validate_model_output` found."""

    rule: LongExplanation
    explanation: str | None = None
    """The whole explanation of the answer that was let through; None when the answer fits the schema."""
    shortened: str | None = None
    problems: tuple[OutputProblem, ...] = ()
    """The one problem the answer had, for the repair it gets when it is not kept after all."""


_LETTING_THROUGH: ContextVar[_LongAnswer | None] = ContextVar("long_explanation", default=None)


@contextmanager
def _letting_through(rule: LongExplanation | None) -> Generator[_LongAnswer | None]:
    """Lets :func:`validate_model_output` pass an answer that is only too long under `rule`."""
    asked = None if rule is None else _LongAnswer(rule)
    token = _LETTING_THROUGH.set(asked)
    try:
        yield asked
    finally:
        _LETTING_THROUGH.reset(token)


class CatalogedPrompt(Protocol):
    """What the guard reads of a registered prompt: its front matter and the schema it answers."""

    @property
    def spec(self) -> PromptSpec:
        """The prompt's validated front matter."""
        ...

    @property
    def schema(self) -> type[BaseModel]:
        """The Pydantic model the front matter's `output_schema` names."""
        ...


class PromptCatalog(Protocol):
    """Where the guard looks prompts up: the prompt registry (v1-e05-t04-prompt-registry).

    :class:`~debate_core.integrations.models.prompt_registry.PromptRegistry` is the implementation.
    It raises its `UnknownPromptError` for a prompt or version that is not registered, and the
    guard lets it through, so an unregistered prompt is refused before any model call too.
    """

    def get(self, prompt_id: str, version: str) -> CatalogedPrompt:
        """`prompt_id` at exactly `version`."""
        ...

    def render(self, prompt: ModelPrompt) -> RenderedPrompt:
        """The text `prompt` sends, as a real router renders it; `PromptRenderError` if it does not fit."""
        ...


@dataclass(frozen=True, slots=True)
class StructuredResult[OutputT: BaseModel]:
    """A strictly valid structured output, the response it came in, and the attempts it took."""

    prompt: ModelPrompt
    """The prompt the call ran: the caller's, never the repair prompt."""
    response: ModelResponse[OutputT]
    """The router's response whose output validated: the call's own, or its repair's."""
    attempts: tuple[OutputAttempt, ...]
    """Every model call made, in order; two when a repair was needed."""
    policy: ValidationPolicy
    """The policy the call was made under."""
    explanation_shortened_from: int | None = None
    """How many characters the explanation had before code shortened it; None when it was not shortened."""

    @property
    def output(self) -> OutputT:
        """The validated answer: as the router returned it, but for an explanation that was shortened."""
        return self.response.output

    @property
    def repair_attempted(self) -> bool:
        """Whether the first answer was invalid and this output came from the repair."""
        return len(self.attempts) > 1

    @property
    def metadata(self) -> GeneratedArtifactMetadata:
        """The provenance anything made from this output is persisted with.

        The route, request id and time are those of the call that produced the output. The prompt is
        the caller's; after a repair, `repair_attempted` is true and `repair_prompt_version` names
        the `model.repair` version that answered.
        """
        produced_by = self.response.metadata
        if not self.repair_attempted:
            return produced_by
        return produced_by.evolve(
            prompt_id=self.prompt.prompt_id,
            prompt_version=self.prompt.prompt_version,
            repair_attempted=True,
            repair_prompt_version=self.response.prompt_version,
        )


class StructuredOutputGuard:
    """Validates, repairs once, and fails typed: the only way application code asks for structured output."""

    def __init__(
        self,
        router: ModelRouter,
        prompts: PromptCatalog,
        *,
        repair_prompt_version: str = REPAIR_PROMPT_VERSION,
    ) -> None:
        """Guard `router`, checking calls against `prompts`.

        Looks the repair prompt up now, so a registry without it fails when the guard is built
        rather than on the first invalid answer. Raises `PromptMismatchError` when the registered
        `model.repair` does not name :class:`RepairedSchema`.
        """
        repair = prompts.get(REPAIR_PROMPT_ID, repair_prompt_version)
        if repair.schema is not RepairedSchema:
            raise PromptMismatchError(
                REPAIR_PROMPT_ID,
                repair_prompt_version,
                field="output_schema",
                registered=_schema_path(repair.schema),
                requested=_schema_path(RepairedSchema),
            )
        self._router = router
        self._prompts = prompts
        self._repair_version = repair.spec.version

    @property
    def prompts(self) -> PromptCatalog:
        """The prompts calls are checked against."""
        return self._prompts

    async def generate[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
        *,
        policy: ValidationPolicy,
        check: OutputCheck[OutputT] | None = None,
        attempt_check: AttemptCheck[OutputT] | None = None,
        explanation: LongExplanation | None = None,
        repeats: ModelPrompt | None = None,
    ) -> StructuredResult[OutputT]:
        """Run `prompt` as `task_class` and return a strictly valid instance of `schema`.

        With `check`, the instance must also pass it: an answer it finds problems with is repaired
        and refused exactly as one that does not fit `schema`. `attempt_check` is the same, and is also
        told the attempt's number; a call passes one or the other, and `ValueError` is raised, before
        any model call, when it passes both.

        With `explanation`, an answer whose only fault is that field's length is kept and the field is
        shortened, as the module docstring sets out.

        `repeats` is the earlier call whose request `prompt` carries, for a prompt whose file names
        :class:`RepeatedSchema`: `schema` must then be the one that call's entry declares.

        Raises `PromptMismatchError` before any model call when `schema` or `task_class` is not
        what the prompt's registry entry declares, and the registry's `UnknownPromptError` when the
        prompt is not registered, and its `PromptRenderError` when the variables do not fit the
        prompt, all before any model call. Raises :class:`ModelOutputError` when the answer and its one
        repair are both invalid. Every other router error passes through unchanged.
        """
        if check is not None and attempt_check is not None:
            raise ValueError("pass either check or attempt_check, not both")
        rendered = self._check_registration(task_class, prompt, schema, repeats)
        attempts: list[OutputAttempt] = []
        attempt_prompt = prompt
        problems: tuple[OutputProblem, ...] = ()
        model_id: str | None = None
        failures = _FailureLines(prompt)
        try:
            for number in range(1, 2 + policy.max_repairs):
                if number > 1:
                    attempt_prompt = repair_prompt(
                        prompt, rendered, schema, problems, version=self._repair_version
                    )
                try:
                    with _letting_through(explanation) as long:
                        response = await self._router.generate_structured(
                            task_class, attempt_prompt, schema, params
                        )
                except InvalidModelOutput as invalid:
                    problems = _described(invalid.problems)
                    model_id = invalid.model_id
                    usage = invalid.usage
                else:
                    whole = None if long is None else long.explanation
                    if long is not None and whole is not None:
                        shortened = response.output.model_copy(update={long.rule.field: long.shortened})
                        response = response.model_copy(update={"output": shortened})
                    if attempt_check is not None:
                        problems = tuple(attempt_check(response.output, number))
                    else:
                        problems = tuple(check(response.output)) if check is not None else ()
                    if long is not None and whole is not None and (problems or not long.rule.usable(whole)):
                        problems = long.problems
                    usage = response.usage
                    if not problems:
                        attempts.append(
                            OutputAttempt(
                                number, attempt_prompt.prompt_id, attempt_prompt.prompt_version, usage=usage
                            )
                        )
                        if number > 1:
                            _log(logging.WARNING, REPAIRED_MESSAGE, prompt, attempts)
                        return StructuredResult(
                            prompt=prompt,
                            response=response,
                            attempts=tuple(attempts),
                            policy=policy,
                            explanation_shortened_from=None if whole is None else len(whole),
                        )
                    model_id = response.route.model_id
                attempts.append(
                    OutputAttempt.refused(
                        number, attempt_prompt.prompt_id, attempt_prompt.prompt_version, problems, usage=usage
                    )
                )
                failures.failed(attempts)
        except BaseException:
            failures.log()
            raise
        failures.log()
        raise ModelOutputError(
            prompt.prompt_id,
            prompt.prompt_version,
            attempt_records=attempts,
            fail_closed=policy.fail_closed,
            model_id=model_id,
        )

    def _check_registration(
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[BaseModel],
        repeats: ModelPrompt | None,
    ) -> RenderedPrompt:
        """Refuse a call its registry entry does not declare, and return the text the call sends."""
        entry = self._prompts.get(prompt.prompt_id, prompt.prompt_version)
        registered = entry.schema
        if (
            registered is RepeatedSchema
            and repeats is not None
            and ASKS_AGAIN.get(prompt.prompt_id) == repeats.prompt_id
        ):
            registered = self._prompts.get(repeats.prompt_id, repeats.prompt_version).schema
        if registered is not schema:
            raise PromptMismatchError(
                prompt.prompt_id,
                prompt.prompt_version,
                field="output_schema",
                registered=_schema_path(registered),
                requested=_schema_path(schema),
            )
        if entry.spec.task_class is not task_class:
            raise PromptMismatchError(
                prompt.prompt_id,
                prompt.prompt_version,
                field="task_class",
                registered=entry.spec.task_class.value,
                requested=task_class.value,
            )
        return self._prompts.render(prompt)


def repair_prompt(
    failed: ModelPrompt,
    rendered: RenderedPrompt,
    schema: type[BaseModel],
    problems: Sequence[OutputProblem],
    *,
    version: str = REPAIR_PROMPT_VERSION,
) -> ModelPrompt:
    """The `model.repair` call for an answer to `failed` that did not fit `schema` for `problems`.

    `rendered` is `failed` as the prompt registry renders it, the text the failed call sent. The
    repair carries it unchanged, so the model gets the task again (the PM's review of 2026-10-24),
    then the schema, at most :data:`MAX_REPORTED_PROBLEMS` problems and the failed prompt's id and
    version. Nothing the model said in the failed answer is in it.
    """
    listed = _described(problems)[:MAX_REPORTED_PROBLEMS]
    return ModelPrompt(
        prompt_id=REPAIR_PROMPT_ID,
        prompt_version=version,
        variables={
            "failed_prompt": f"{failed.prompt_id}@{failed.prompt_version}",
            "failed_system": rendered.system,
            "failed_user": rendered.user,
            "schema_name": schema.__name__,
            "json_schema": json.dumps(schema.model_json_schema(), indent=2, sort_keys=True),
            "problems": [
                {"loc": list(problem.loc), "type": problem.type, "msg": problem.msg} for problem in listed
            ],
        },
    )


def repaired_prompt_id(prompt: ModelPrompt) -> str | None:
    """The id of the prompt a `model.repair` call repairs; `None` for any other call (v1-e09-t16).

    Read from the `failed_prompt` variable :func:`repair_prompt` sets, `<prompt id>@<version>`. The router
    sends a repair on the route of the call it repairs when the routing file gives that prompt a route of
    its own, so card.select's repair is answered by card.select's model, never another. A repair that
    does not say what it repairs names nothing, and keeps the class route.
    """
    if prompt.prompt_id != REPAIR_PROMPT_ID:
        return None
    failed = prompt.variables.get("failed_prompt")
    if not isinstance(failed, str):
        return None
    prompt_id, separator, version = failed.rpartition("@")
    return prompt_id if separator and prompt_id and version else None


def route_owner_id(prompt: ModelPrompt) -> str | None:
    """The other prompt whose route a call of `prompt` takes, or `None` when it takes its own (v1-e09-t58).

    A repair takes the route of the call it repairs, and a prompt that asks another's request once more
    (:data:`ASKS_AGAIN`) that prompt's. A repair of such a call takes it too, so whatever model answers a
    request first also answers it again.
    """
    repaired = repaired_prompt_id(prompt)
    asked = prompt.prompt_id if repaired is None else repaired
    return ASKS_AGAIN.get(asked, repaired)


def validate_model_output[OutputT: BaseModel](
    schema: type[OutputT],
    answer: object,
    *,
    prompt: ModelPrompt,
    model_id: str | None,
    usage: ModelUsage | None = None,
) -> OutputT:
    """`answer` as an instance of `schema`, validated strictly, or `InvalidModelOutput` without its values.

    The one validation every router applies to a structured answer. `answer` is what the model
    gave: the input of its tool call, or `None` when it never called the tool. It is validated as
    JSON in strict mode with extra keys forbidden at every depth.

    `usage` is what the call that produced the answer used. A refused answer was still a billed
    call, so the error carries it, for usage telemetry and the budget guard (v1-e05-t07).

    The error is raised outside the `except`, so it carries no chained `ValidationError`, whose
    text quotes the answer.

    Inside a guard's call that passed a :class:`LongExplanation`, an answer that is only too long there is
    returned instead, its explanation whole: the guard shortens it, or refuses it after all.
    """
    long = _LETTING_THROUGH.get()
    if long is not None:
        long.explanation = None  # A router may ask again within one call; only its last answer counts.
    if answer is None:
        problems: tuple[OutputProblem, ...] = (missing_tool_call(),)
    else:
        try:
            document = pydantic_core.to_json(answer)
        except PydanticSerializationError:
            problems = (OutputProblem(loc=(), type=NOT_JSON, msg="the answer is not a JSON value"),)
        else:
            try:
                return schema.model_validate_json(document, strict=True, extra="forbid")
            except ValidationError as error:
                problems = output_problems(error)
            if long is not None and _is_only_too_long(problems, long.rule.field):
                kept = _with_its_explanation_whole(schema, answer, problems, long)
                if kept is not None:
                    return kept
    raise InvalidModelOutput(
        prompt.prompt_id,
        prompt.prompt_version,
        describe_problems(problems),
        model_id=model_id,
        problems=problems,
        usage=usage,
    )


def validate_refused_answer[OutputT: BaseModel](
    schema: type[OutputT], answer: object, refusal: InvalidModelOutput
) -> OutputT:
    """`answer`, saved with the `refusal` it met, as an instance of `schema` when the guard asking now lets
    it through as only too long; otherwise `refusal` is raised as it was recorded.

    The refusal's own problems decide, never the answer validated again, so an answer refused for anything
    else, one cut off at the token limit among them, is refused for that however long its explanation is.
    """
    long = _LETTING_THROUGH.get()
    if long is None or not _is_only_too_long(refusal.problems, long.rule.field):
        raise refusal
    long.explanation = None
    kept = _with_its_explanation_whole(schema, answer, refusal.problems, long)
    if kept is None:
        raise refusal
    return kept


def _is_only_too_long(problems: Sequence[OutputProblem], field: str) -> bool:
    """Whether `problems` is one problem, and it is the length of the top-level `field`."""
    return [(problem.loc, problem.type) for problem in problems] == [((field,), "string_too_long")]


def _with_its_explanation_whole[OutputT: BaseModel](
    schema: type[OutputT], answer: object, problems: tuple[OutputProblem, ...], long: _LongAnswer
) -> OutputT | None:
    """`answer`, whose one problem is its explanation's length, as an instance holding that explanation
    whole; None when it cannot be shortened, or does not fit the schema once it is."""
    if not isinstance(answer, Mapping):
        return None
    given = cast("Mapping[str, object]", answer)
    field = long.rule.field
    whole = given.get(field)
    if not isinstance(whole, str):
        return None
    shortened = long.rule.shorten(whole)
    if shortened is None or shortened == whole:
        return None
    try:
        document = pydantic_core.to_json({**given, field: shortened})
        fitting = schema.model_validate_json(document, strict=True, extra="forbid")
    except ValidationError:
        return None
    long.explanation, long.shortened, long.problems = whole, shortened, problems
    return fitting.model_copy(update={field: whole})


def missing_tool_call(detail: str = "the answer did not call the schema's tool") -> OutputProblem:
    """The problem of an answer that never called the schema's tool, which `toolChoice` `auto` allows."""
    return OutputProblem(loc=(), type=MISSING_TOOL_CALL, msg=detail)


def _described(problems: Sequence[OutputProblem]) -> tuple[OutputProblem, ...]:
    """`problems`, or one generic problem when a router gave none; never the refusal's message."""
    if problems:
        return tuple(problems)
    return (
        OutputProblem(
            loc=(), type=UNDESCRIBED_OUTPUT, msg="the answer is not a valid instance of the schema"
        ),
    )


def _schema_path(schema: type[BaseModel]) -> str:
    return f"{schema.__module__}.{schema.__qualname__}"


class _FailureLines:
    """The `failed validation` lines of one call, held until the call ends (v1-e08-t32).

    A first answer that fails may yet be repaired, and then its line is not written: the repair's
    one line, :data:`REPAIRED_MESSAGE`, says both. Any other ending (the repair invalid too, or a
    call that raises) writes every held line, in order, with the records today's guard wrote.
    """

    def __init__(self, prompt: ModelPrompt) -> None:
        self._prompt = prompt
        self._held: list[tuple[OutputAttempt, ...]] = []

    def failed(self, attempts: Sequence[OutputAttempt]) -> None:
        """The latest of `attempts` failed validation: hold its line."""
        self._held.append(tuple(attempts))

    def log(self) -> None:
        """Write every held line, once."""
        held, self._held = self._held, []
        for attempts in held:
            _log(logging.WARNING, FAILED_MESSAGE, self._prompt, attempts)


def _log(level: int, message: str, prompt: ModelPrompt, attempts: Sequence[OutputAttempt]) -> None:
    last = attempts[-1]
    logger.log(
        level,
        message,
        extra={
            "prompt_id": prompt.prompt_id,
            "prompt_version": prompt.prompt_version,
            "attempt": last.number,
            "attempts": len(attempts),
            "error_count": last.error_count,
        },
    )
