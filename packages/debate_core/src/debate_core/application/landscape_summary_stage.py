"""The stage that has a model write the positions' summaries, and says which are printed (`v1-e32-t70`).

A landscape run gives it the report it built (:class:`PositionSummaryStage`). It works on the report's own
rows, never a card's evidence, a cite, a school, a code or a count of teams.

## What a run does with it

* :attr:`SummaryMode.SAVED`, every run's default: prints the summaries this machine saved that still pass,
  and asks no model.
* :attr:`SummaryMode.LIVE`: first asks about each position over the minimum whose saved summary no longer
  stands, then prints. A dry run counts what it would ask, and writes nothing.
* :attr:`SummaryMode.PLAN`: prepares the prompts and prints nothing: what the coach's test draws from.

A summary is printed only when the coach's file accepted its prompt version and model
(:attr:`~debate_core.domain.landscape_summaries.SummaryRules.accepted`). Until the coach's reading passes,
none is.

## Read again on every run

A saved summary is printed only while its position is over the minimum and not on the coach's list, every
input it cites is still held (:func:`~debate_core.arguments.landscape.position_summaries.still_stands`), it
passes the checks in code, and it names no school, team code or tournament of today's disclosures.

## Names

* **A prompt** is scanned before the first call (:func:`~debate_core.arguments.landscape.model_stage.
  name_scan`, over the disclosed inputs). One hit in any prompt and nothing is asked.
* **A cassette**, in a recording, is scanned after the call that wrote it. A hit stops the calls.
* **A summary**, just written or saved, is scanned by the bundle scan's own function as the line schools.md
  would hold. A hit drops that summary, keeps no sentence of it, and is counted. It is not asked about again
  until its inputs change, and it gets no retry.

Whatever stops the calls, the run goes on and its report is made with the summaries it has: a provider
error, the cost cap, a name. :attr:`SummaryCounts.stopped_by` says which. Logs and counts hold numbers only.
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from enum import StrEnum
from typing import Final, cast

from debate_core.application.budget import BudgetExceededError
from debate_core.application.cassette_filing import filed_under
from debate_core.application.errors import DomainError, OutputProblem, ProviderError
from debate_core.application.landscape_bundle_files import SCHOOL_VIEW_FILES
from debate_core.application.landscape_scan import scan_bundle
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.model_errors import ModelOutputError, ValidationPolicy
from debate_core.application.ports.position_summary_store import PositionSummaryStore
from debate_core.application.structured_output import StructuredOutputGuard, repair_prompt
from debate_core.arguments.landscape.model_stage import name_scan
from debate_core.arguments.landscape.position_summaries import (
    PositionInputs,
    SummaryVocabulary,
    answer_problems,
    as_today,
    digest_of,
    position_inputs,
    still_stands,
)
from debate_core.arguments.landscape.render import SUMMARY_LEAD
from debate_core.arguments.landscape.source_headings import CaselistNames
from debate_core.arguments.landscape.tag_scrub import DisclosedNames, card_tag, code_words
from debate_core.domain.caselist import Disclosure
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_pages import SCHOOL_VIEW_FILE
from debate_core.domain.landscape_report import LandscapeReport
from debate_core.domain.landscape_summaries import (
    AcceptedSummaries,
    PositionSummaryAnswer,
    SavedSentence,
    SavedSummary,
    SummaryOutcome,
    SummaryRules,
)
from debate_core.domain.model_contracts import ModelPrompt, TaskClass

__all__ = [
    "POSITION_SUMMARY_MODEL_ID",
    "POSITION_SUMMARY_PROMPT_ID",
    "POSITION_SUMMARY_VERSION",
    "REPORT_CAP_USD",
    "SUMMARY_TASK_CLASS",
    "PositionSummaryStage",
    "StopReason",
    "SummariesNotAccepted",
    "SummaryCounts",
    "SummaryMaterial",
    "SummaryMode",
    "SummaryRun",
    "SummaryWriter",
]

logger = logging.getLogger(__name__)

POSITION_SUMMARY_PROMPT_ID: Final = "landscape.position_summary"
POSITION_SUMMARY_VERSION: Final = "1.0.0"
POSITION_SUMMARY_MODEL_ID: Final = "anthropic.claude-sonnet-4-6"
"""The one model that writes positions' summaries (the PM's ruling of 2026-12-30)."""
SUMMARY_TASK_CLASS: Final = TaskClass.COMPLEX_REASONING
SUMMARY_POLICY: Final = ValidationPolicy(fail_closed=False)
"""A summary writes no evidence, so it is not an evidence-integrity action."""

REPORT_CAP_USD: Final = 1.50
"""The most one report's summaries may cost (the PM's ruling of 2026-12-30)."""

TOKENS_PER_CHARACTER: Final = 0.5
"""What the cost at most counts a prompt at: 95 earlier landscape calls ran at 0.30 at the highest."""
TOKENS_AROUND_A_CALL: Final = 400
"""What a provider adds around a tool call, beside the prompt and the schema counted above."""


class SummaryMode(StrEnum):
    SAVED = "saved"
    LIVE = "live"
    PLAN = "plan"


class StopReason(StrEnum):
    """Why the stage stopped asking before it was done. The report is made either way."""

    PROMPT_NAMES_SOMEONE = "PROMPT_NAMES_SOMEONE"
    CASSETTE_NAMES_SOMEONE = "CASSETTE_NAMES_SOMEONE"
    COST_CAP = "COST_CAP"
    PROVIDER = "PROVIDER"


class SummariesNotAccepted(DomainError):
    """A report asked a model for summaries the coach's reading has not accepted."""


@dataclass(frozen=True, slots=True)
class SummaryWriter:
    """What the stage asks through: the guard over the prompt's route, and what a call on it costs."""

    guard: StructuredOutputGuard
    model_id: str
    usd_per_1k: tuple[float, float]
    """The route's input and output prices."""
    max_tokens: int
    cassette_texts: Callable[[], Mapping[str, str]] | None = None
    """In a recording, every cassette a summary's call may have written, by path; None otherwise."""

    @property
    def basis(self) -> AcceptedSummaries:
        return AcceptedSummaries(prompt_version=POSITION_SUMMARY_VERSION, model_id=self.model_id)

    def most_usd(self, held: PositionInputs) -> float:
        """The most asking about `held` can cost: its call and the one retry, each answered at full length."""
        prompt = _prompt(held)
        rendered = self.guard.prompts.render(prompt)
        problems = [OutputProblem(loc=(), type="problem", msg="x" * 80)] * 10
        retry = self.guard.prompts.render(repair_prompt(prompt, rendered, PositionSummaryAnswer, problems))
        schema = len(json.dumps(PositionSummaryAnswer.model_json_schema()))
        read, wrote = self.usd_per_1k
        return sum(
            (
                (
                    (len(one.system or "") + len(one.user) + schema) * TOKENS_PER_CHARACTER
                    + TOKENS_AROUND_A_CALL
                )
                * read
                + self.max_tokens * wrote
            )
            / 1000
            for one in (rendered, retry)
        )


@dataclass(frozen=True, slots=True)
class SummaryMaterial:
    """A report's positions ready to be asked about, with the names no prompt or summary may hold."""

    caselist: str
    topic_id: str
    read: int
    """Positions the report lists."""
    left_out: int
    """Of those, the ones on the coach's list."""
    under_minimum: int
    """Of the rest, the ones two teams, three tags or a shared tag short."""
    positions: tuple[PositionInputs, ...] = field(repr=False)
    """The others, in report order."""
    vocabulary: SummaryVocabulary = field(repr=False)
    caselist_names: Mapping[str, Sequence[str]] = field(repr=False)
    tournaments: Collection[str] = field(repr=False)
    disclosures: Sequence[Disclosure] = field(repr=False)

    @property
    def words_taken_out(self) -> int:
        return sum(one.words_taken_out for one in self.positions)

    def prompt_names_someone(self, held: PositionInputs) -> bool:
        return self._inputs_name_someone(one.text for one in held.disclosed)

    def _inputs_name_someone(self, texts: Iterable[str]) -> bool:
        # A list of objects, so the scan reads each text alone and no match spans two.
        listed = json.dumps([{"text": text} for text in texts])
        return name_scan([listed], self.caselist_names, self.tournaments).named

    def cassette_names_someone(self, text: str) -> bool:
        """Whether a cassette's answer names someone, or the disclosed inputs it holds do."""
        recorded = cast("dict[str, dict[str, object]]", json.loads(text))
        answers = [one for one in _strings(recorded["response"].get("output")) if one.strip()]
        if self.naming({str(at): one for at, one in enumerate(answers)}):
            return True
        prompt = cast("dict[str, dict[str, object]]", recorded["request"].get("prompt") or {})
        inputs = (prompt.get("variables") or {}).get("inputs")
        if not isinstance(inputs, str):
            return False
        return self._inputs_name_someone(
            one["text"] for one in json.loads(inputs) if one["is"] != "description"
        )

    def naming(self, lines: Mapping[str, str]) -> frozenset[str]:
        """The positions whose summary names a school, a team code, a tournament or a path."""
        order = list(lines)
        text = "\n".join(f"{SUMMARY_LEAD}{' '.join(lines[one].split())}" for one in order)
        scan = scan_bundle({SCHOOL_VIEW_FILE: text}, self.disclosures, school_view_files=SCHOOL_VIEW_FILES)
        return frozenset(order[hit.line_number - 1] for hit in scan.hits)


def summary_material(
    *,
    caselist: str,
    reading: SeedReading,
    taxonomy: Taxonomy,
    report: LandscapeReport,
    rules: SummaryRules,
) -> SummaryMaterial:
    """The report's positions, each disclosed text through the scrub every landscape prompt uses."""
    names = CaselistNames(reading.caselist_names)
    codes = code_words(reading.caselist_names)
    disclosed = DisclosedNames.of_sources(reading.sources)
    topic = report.header.topic_id
    asked = [one for one in report.positions if not rules.leaves_out(topic, one.position_id, one.kind)]
    prepared = [
        position_inputs(report, one, lambda text: card_tag(text, (), names, codes, disclosed))
        for one in asked
    ]
    over = tuple(one for one in prepared if one.clears_the_minimum)
    return SummaryMaterial(
        caselist=caselist,
        topic_id=topic,
        read=len(report.positions),
        left_out=len(report.positions) - len(asked),
        under_minimum=len(prepared) - len(over),
        positions=over,
        vocabulary=SummaryVocabulary.of(taxonomy),
        caselist_names=reading.caselist_names,
        tournaments=frozenset(one.tournament for one in reading.disclosures if one.tournament),
        disclosures=reading.disclosures,
    )


@dataclass(frozen=True, slots=True)
class SummaryCounts:
    """What the stage did, as numbers."""

    to_ask: int = 0
    """Positions with no saved summary that stands: what a live run asks, or a dry run would."""
    prompts_naming_someone: int = 0
    asked: int = 0
    calls: int = 0
    """Model calls made, retries included."""
    outcomes: Mapping[str, int] = field(default_factory=dict[str, int])
    """What asking came to, by :class:`~debate_core.domain.landscape_summaries.SummaryOutcome`."""
    stopped_by: StopReason | None = None
    dropped_for_a_name: int = 0
    """Saved summaries today's names dropped, in this run."""
    printed: int = 0


@dataclass(frozen=True, slots=True)
class SummaryRun:
    """What a landscape run gets back: the lines to print, the counts, and what was prepared."""

    lines: Mapping[str, str] = field(repr=False)
    """Each printed position's summary, by id."""
    counts: SummaryCounts
    material: SummaryMaterial | None = field(default=None, repr=False)
    """None when the run had nothing to read: no summary accepted or saved, and none asked for."""


class PositionSummaryStage:
    """Asks about positions, keeps what was answered, and says which summaries a report prints."""

    def __init__(
        self,
        *,
        store: PositionSummaryStore,
        rules: SummaryRules,
        today: Callable[[], date],
        writer: SummaryWriter | None = None,
    ) -> None:
        self._store = store
        self._rules = rules
        self._today = today
        self._writer = writer

    def refuse_unless_accepted(self) -> None:
        """No report asks for a summary by a prompt version and model the coach's reading has not passed."""
        if self._writer is None or self._writer.basis != self._rules.accepted:
            raise SummariesNotAccepted(
                "the coach's reading has not accepted this prompt version and model, so no report may ask "
                "for summaries; config/landscape/position_summaries.yaml says what is accepted"
            )

    async def run(
        self,
        mode: SummaryMode,
        *,
        caselist: str,
        reading: SeedReading,
        taxonomy: Taxonomy,
        report: LandscapeReport,
        dry_run: bool,
    ) -> SummaryRun:
        """The summaries of `report`, asking first when `mode` is live."""
        if mode is SummaryMode.LIVE:
            self.refuse_unless_accepted()
        accepted = self._rules.accepted
        saved = await self._store.read(caselist)
        if mode is SummaryMode.SAVED and (accepted is None or not saved):
            return SummaryRun(lines={}, counts=SummaryCounts())
        material = summary_material(
            caselist=caselist, reading=reading, taxonomy=taxonomy, report=report, rules=self._rules
        )
        if mode is SummaryMode.PLAN or accepted is None:
            return SummaryRun(lines={}, counts=SummaryCounts(), material=material)
        dropped = await self._drop_named(material, dry_run=dry_run)
        counts = SummaryCounts()
        if mode is SummaryMode.LIVE:
            counts = await self.ask(material, material.positions, dry_run=dry_run)
        lines = await self.passing(material, accepted)
        return SummaryRun(
            lines=lines,
            counts=replace(counts, dropped_for_a_name=dropped, printed=len(lines)),
            material=material,
        )

    async def passing(self, material: SummaryMaterial, basis: AcceptedSummaries) -> dict[str, str]:
        """Each position's saved summary by `basis` that stands today, passes the checks and names no one."""
        answers = await self.answers(material, basis)
        return {of: " ".join(one.text for one in answer.sentences) for of, answer in answers.items()}

    async def answers(
        self, material: SummaryMaterial, basis: AcceptedSummaries
    ) -> dict[str, PositionSummaryAnswer]:
        """:meth:`passing`'s summaries, each sentence with the ids today's inputs give what it cites."""
        held = {one.position_id: one for one in material.positions}
        found = {
            one.position_id: as_today(one, held[one.position_id])
            for one in await self._store.read(material.caselist)
            if one.topic_id == material.topic_id
            and one.outcome is SummaryOutcome.WRITTEN
            and one.position_id in held
            and _answers_for(one, held[one.position_id], basis, material)
        }
        named = material.naming(
            {of: " ".join(one.text for one in answer.sentences) for of, answer in found.items()}
        )
        return {of: answer for of, answer in found.items() if of not in named}

    async def _drop_named(self, material: SummaryMaterial, *, dry_run: bool) -> int:
        """Take the sentences of every saved summary that names someone today out of the file."""
        saved = await self._store.read(material.caselist)
        lines = {
            str(at): " ".join(sentence.text for sentence in one.sentences)
            for at, one in enumerate(saved)
            if one.sentences
        }
        named = {int(at) for at in material.naming(lines)}
        if named and not dry_run:
            await self._store.replace(
                material.caselist,
                [
                    one.evolve(outcome=SummaryOutcome.NAME, sentences=()) if at in named else one
                    for at, one in enumerate(saved)
                ],
            )
        return len(named)

    async def ask(
        self, material: SummaryMaterial, chosen: Sequence[PositionInputs], *, dry_run: bool = False
    ) -> SummaryCounts:
        """Ask about each of `chosen` that has no answer that stands, saving each as it comes."""
        writer = self._writer
        if writer is None:
            raise ValueError("this stage was built with no model to ask")
        saved = {(one.topic_id, one.position_id): one for one in await self._store.read(material.caselist)}
        waiting = [
            held
            for held in chosen
            if (known := saved.get((held.topic_id, held.position_id))) is None
            or not _answers_for(known, held, writer.basis, material)
        ]
        naming = sum(material.prompt_names_someone(held) for held in waiting)
        counts = SummaryCounts(to_ask=len(waiting), prompts_naming_someone=naming)
        if naming:
            return replace(counts, stopped_by=StopReason.PROMPT_NAMES_SOMEONE)
        if dry_run:
            return counts
        outcomes: Counter[str] = Counter()
        calls = 0
        stopped: StopReason | None = None
        cassettes = writer.cassette_texts
        before = dict(cassettes()) if cassettes is not None else {}
        for held in waiting:
            try:
                result, made = await self._answer(writer, material, held)
            except BudgetExceededError:
                stopped = StopReason.COST_CAP
                break
            except ProviderError as error:
                logger.warning("position summaries interrupted", extra={"error": type(error).__name__})
                stopped = StopReason.PROVIDER
                break
            calls += made
            outcomes[result.outcome.value] += 1
            saved[(held.topic_id, held.position_id)] = result
            await self._store.replace(material.caselist, list(saved.values()))
            if cassettes is not None:
                after = dict(cassettes())
                written = [text for name, text in after.items() if before.get(name) != text]
                if any(material.cassette_names_someone(text) for text in written):
                    stopped = StopReason.CASSETTE_NAMES_SOMEONE
                    break
                before = after
        return replace(
            counts,
            asked=outcomes.total(),
            calls=calls,
            outcomes=dict(sorted(outcomes.items())),
            stopped_by=stopped,
        )

    async def _answer(
        self, writer: SummaryWriter, material: SummaryMaterial, held: PositionInputs
    ) -> tuple[SavedSummary, int]:
        def names(answer: PositionSummaryAnswer) -> bool:
            said = " ".join(one.text for one in answer.sentences)
            return bool(material.naming({held.position_id: said}))

        def check(answer: PositionSummaryAnswer) -> tuple[OutputProblem, ...]:
            # An answer that names someone gets no retry: it is dropped below.
            if names(answer):
                return ()
            return tuple(
                OutputProblem(loc=("sentences",), type=one.type, msg=one.msg)
                for one in answer_problems(answer, held, material.vocabulary)
            )

        outcome = SummaryOutcome.WRITTEN
        sentences: tuple[SavedSentence, ...] = ()
        try:
            with filed_under(material.caselist):
                answered = await writer.guard.generate(
                    SUMMARY_TASK_CLASS,
                    _prompt(held),
                    PositionSummaryAnswer,
                    policy=SUMMARY_POLICY,
                    check=check,
                )
        except ModelOutputError as invalid:
            outcome, calls = SummaryOutcome.REFUSED, invalid.attempts
        else:
            calls = len(answered.attempts)
            if names(answered.output):
                outcome = SummaryOutcome.NAME
            elif not answered.output.sentences:
                outcome = SummaryOutcome.NOTHING
            else:
                by_id = held.by_id()
                sentences = tuple(
                    SavedSentence(text=one.text, cites=tuple(by_id[name].digest for name in one.supports))
                    for one in answered.output.sentences
                )
        return (
            SavedSummary(
                topic_id=held.topic_id,
                position_id=held.position_id,
                prompt_version=writer.basis.prompt_version,
                model_id=writer.basis.model_id,
                description=digest_of(held.description),
                inputs=tuple(one.digest for one in held.disclosed),
                outcome=outcome,
                sentences=sentences,
                written_on=self._today(),
            ),
            calls,
        )


def _prompt(held: PositionInputs) -> ModelPrompt:
    return ModelPrompt(
        prompt_id=POSITION_SUMMARY_PROMPT_ID,
        prompt_version=POSITION_SUMMARY_VERSION,
        variables=held.variables(),
    )


def _answers_for(
    saved: SavedSummary, held: PositionInputs, basis: AcceptedSummaries, material: SummaryMaterial
) -> bool:
    """Whether what was saved still answers for `held`: by `basis`, for these inputs, past the checks."""
    return (
        (saved.prompt_version, saved.model_id) == (basis.prompt_version, basis.model_id)
        and still_stands(saved, held)
        and not answer_problems(as_today(saved, held), held, material.vocabulary)
    )


def _strings(value: object) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for inner in cast("Mapping[str, object]", value).values():
            yield from _strings(inner)
    elif isinstance(value, Sequence):
        for inner in cast("Sequence[object]", value):
            yield from _strings(inner)
