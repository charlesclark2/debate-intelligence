"""Asking a model where a card's evidence is and what to mark in it: `card.select` and `card.markup`.

:class:`CardSelector` is the one place either prompt is called from, and `card.extend`, the second
look a cut is given when a selector is built to give one, and `card.trim`, asked where a joined
cut's argument starts and ends (v1-e09-t46 and t56; no selector does either, outside the
evaluation). Every call goes through the
:class:`~debate_core.application.structured_output.StructuredOutputGuard` with
:data:`SELECTION_POLICY`, which is fail-closed: an evidence-integrity action never gets a default,
partial or coerced answer (v1-e05-t06-card-selection-contract). Each call also passes the guard a
check from :mod:`debate_core.evidence.selection_guard`, so an answer whose offsets fall outside the
snapshot or the selection, or whose free text repeats the snapshot, is repaired once and then
refused with :class:`~debate_core.application.model_errors.ModelOutputError`, exactly like an answer
that does not fit its schema. An answer of `card.select` or `card.markup` whose only fault is an
explanation over the schema's limit is the one kept without a repair: code shortens the explanation
(:mod:`debate_core.evidence.explanations`, v1-e09-t62) and touches nothing else.

A selector built to ask again asks `card.mark_again` once when an accepted markup underlines every word of
the cut (v1-e09-t58, :meth:`CardSelector.mark_up_measured`). No card is refused, shortened or stripped of
underlining for it.

One built to select again asks `card.select_again` once when an accepted selection's passages lie far
apart (v1-e09-t73, :mod:`debate_core.evidence.far_passages`), before they are joined, so a cut is marked up
once. The first selection is kept whole unless the second is better by that module's rule. No selector does
it outside dev's setting and the evaluation.

A repair resends the call's rendered prompt, numbered snapshot included, with the problems; the
problems name fields, counts and offsets, never the answer's text (v1-e05-t05).

What comes back is a :class:`~debate_core.evidence.selection_contract.GeneratedCardSelection` or
:class:`~debate_core.evidence.selection_contract.GeneratedCardMarkup`, holding the answer with
`result.metadata.with_inputs(snapshot_ids=..., retrieval_ids=...)`. Turning it into evidence is span
extraction's (`v1-e03-t03`); the pipeline that does that and saves a card is `v1-e06-t02`.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Final

from pydantic import JsonValue

from debate_core.application.budget import BudgetExceededError, UnpricedModelError, UnreadableUsageLog
from debate_core.application.errors import OutOfTimeError, OutputProblem, ProviderError
from debate_core.application.model_errors import ModelOutputError, ValidationPolicy
from debate_core.application.snapshot_service import LoadedSnapshot
from debate_core.application.structured_output import (
    LongExplanation,
    PromptCatalog,
    StructuredOutputGuard,
    StructuredResult,
)
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, RenderedPrompt, TaskClass
from debate_core.domain.provenance import SourcedArtifactMetadata
from debate_core.evidence.card_types import CardType
from debate_core.evidence.cut_extension import extension_problems, lengthened, read_labels
from debate_core.evidence.cut_trim import trim_problems, trimmed
from debate_core.evidence.explanations import shorten_explanation
from debate_core.evidence.far_passages import joins_distant_parts, judge_second_selection, lie_far_apart
from debate_core.evidence.labelled_markup_contract import LabelledMarkup
from debate_core.evidence.labelled_passages import LabelledPassages
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.paragraph_edges import join_passages, passages_touch, widen_to_paragraph_edges
from debate_core.evidence.selection_contract import (
    CARD_EXTEND_PROMPT_ID,
    CARD_MARK_AGAIN_PROMPT_ID,
    CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_AGAIN_PROMPT_ID,
    CARD_SELECT_PROMPT_ID,
    CARD_TRIM_PROMPT_ID,
    CardSelection,
    CutExtension,
    CutTrim,
    GeneratedCardMarkup,
    GeneratedCardSelection,
    LabelledCutExtension,
    MarkedAgain,
    MarkupSuggestion,
    NeedAlignment,
    SecondAnswer,
    SecondLook,
    SecondSelection,
    SelectedAgain,
    TrimLook,
)
from debate_core.evidence.selection_guard import (
    GuardProblem,
    GuardProblemType,
    SnapshotWords,
    markup_problems,
    quoted_text_problems,
    selection_problems,
)
from debate_core.evidence.sentences import SENTENCE_RULE_VERSION
from debate_core.evidence.span_merge import merge_same_style_spans
from debate_core.evidence.underline_share import distance_from_band, underline_share, underlines_every_word
from debate_core.evidence.word_edges import snap_markup, snap_selection

__all__ = [
    "CARD_MARKUP_VERSION",
    "CARD_MARK_AGAIN_VERSION",
    "CARD_SELECT_TYPED_VERSION",
    "CARD_SELECT_VERSION",
    "CARD_TYPE_FROM_VERSION",
    "EXTEND_LABELS_FROM_VERSION",
    "MARKUP_LABELS_FROM_VERSION",
    "MARKUP_FOR_WHOLE_SENTENCES",
    "MARKUP_SENTENCE_RULES",
    "MARKUP_SNAP_AND_MERGE_FROM_VERSION",
    "MARKUP_SHARE_CHECK_FROM_VERSION",
    "MARKUP_SNAP_AND_MERGE_REVISION",
    "SECOND_STEP_MAX_TOKENS",
    "SECOND_STEP_SELECT_VERSION",
    "SELECTION_POLICY",
    "SELECTION_SNAP_FROM_VERSION",
    "SELECTION_TASK_CLASS",
    "CardSelector",
    "MarkupOutcome",
    "guided_card_types",
    "labels_what_it_passes",
    "markup_sentence_rule",
    "markup_snap_and_merge_revision",
    "offered_card_types",
    "snaps_selection",
    "takes_card_type",
]

CARD_SELECT_VERSION: Final = "1.1.0"
"""The version of `card.select` a selector runs unless it is built with another: the promoted one
(`config/promoted.yaml`, v1-e09-t11)."""

CARD_SELECT_TYPED_VERSION: Final[str | None] = None
"""The promoted version of `card.select` a cut of a known type selects with, beside
:data:`CARD_SELECT_VERSION`, or None: no typed version is promoted, and such a cut selects as any other
(v1-e09-t34). It is `config/promoted.yaml`'s `typed_prompts` pin, and a test refuses either changed alone."""

CARD_MARKUP_VERSION: Final = "2.0.0"
"""The version of `card.markup` a selector runs unless it is built with another: the promoted one
(`config/promoted.yaml`, v1-e09-t55)."""

CARD_MARK_AGAIN_VERSION: Final[str | None] = None
"""The promoted version of `card.mark_again`, which prod's `cut` and the cut worker ask once about a card
with every word underlined, or None: none is promoted, and prod asks nothing (v1-e09-t68). It is
`config/promoted.yaml`'s pin, and a test refuses either changed alone. The composition roots read it: a
selector asks only what it is built with."""

SELECTION_SNAP_FROM_VERSION: Final = "1.1.0"
"""The first `card.select` version whose passages are widened to whole words (v1-e09-t09).

A 1.0.0 selection is not widened to whole words. Every version's cut is then one passage that starts and
ends at its paragraphs' edges (v1-e09-t43 and v1-e09-t25, in :meth:`CardSelector.select`).
Production has cut with 1.1.0 since v1-e09-t11.
"""

MARKUP_SNAP_AND_MERGE_FROM_VERSION: Final = "1.1.0"
"""The first `card.markup` version whose answers are snapped to whole words and merged (v1-e09-t10).

From it on, each span the model answers is widened to whole words
(:func:`~debate_core.evidence.word_edges.snap_markup`, the PM's amendment of 2026-12-10), and then
overlapping or touching spans of one style are joined
(:func:`~debate_core.evidence.span_merge.merge_same_style_spans`), before the guard. 1.0.0 is used
exactly as answered.
"""

MARKUP_SNAP_AND_MERGE_REVISION: Final = "1"
"""What :meth:`CardSelector.mark_up` does to an answer from :data:`MARKUP_SNAP_AND_MERGE_FROM_VERSION`
on, as one revision: the snap, the merge, and when the first answer is repaired instead (v1-e09-t10).

A card span report records the revision its cut ran (`run.markup_snap_and_merge`; a report written
before v1-e09-t10 names none, and ran none). Raise it with any change to
:func:`~debate_core.evidence.word_edges.snap_markup`,
:func:`~debate_core.evidence.span_merge.merge_same_style_spans` or `mark_up`'s rule that changes
what a cut keeps: the card span harness then checks a report cut under another revision only as a
record of what was recorded, and its replayed report beside it is written again.
"""

MARKUP_SHARE_CHECK_FROM_VERSION: Final = "1.3.0"
"""The first `card.markup` version whose answers have their underline share checked (v1-e09-t13).

From it on, :meth:`CardSelector.mark_up_measured` measures the kept answer's underline share and asks
`card.markup` once more when it falls outside 25-60% (the PM's rulings of 2026-12-15). An earlier version
is asked once and sent exactly the variables it always was, and
:data:`MARKUP_SNAP_AND_MERGE_REVISION` does not change.
"""

MARKUP_LABELS_FROM_VERSION: Final = "2.0.0"
"""The first `card.markup` version that names sentences and words by number (v1-e09-t18, ADR-0022).

From it on, the model is shown the selection's sentences with labels and their words with numbers
(:class:`~debate_core.evidence.labelled_passages.LabelledPassages`) and answers with a
:class:`~debate_core.evidence.labelled_markup_contract.LabelledMarkup`, which is turned into offsets before
anything else reads it. 2.0.0 comes from 1.1.0: its answer is snapped, merged and repaired as 1.1.0's is,
and its share is not checked, which stays 1.3.x's.
"""

MARKUP_SENTENCE_RULES: Final[Mapping[str, str]] = {"2.0.0": "1", "2.1.0": "1", "2.2.0": "1", "2.3.0": "1"}
"""The sentence rule (:data:`~debate_core.evidence.sentences.SENTENCE_RULE_VERSION`) each labelled
`card.markup` version is shown with. Which sentence a number means is part of the prompt's contract, so a
changed rule needs a new version here (the PM's ruling Q1 of 2026-12-22)."""

MARKUP_FOR_WHOLE_SENTENCES: Final = frozenset({"2.3.0"})
"""The `card.markup` versions that tell the model each sentence it underlines any part of is underlined whole
(v1-e09-t54). That is true only with `whole_sentences` on, so :class:`CardSelector` refuses one without it."""

CARD_TYPE_FROM_VERSION: Final = "1.4.0"
"""The first `card.select` version whose template reads the card's type (v1-e09-t17).

From it on, :meth:`CardSelector.select` sends the type it is given, or null when none is known; the
template renders the coach-approved paragraph for a tested type and nothing otherwise. An earlier
version is sent exactly what it was before, and a type given for it is refused.
"""

SECOND_STEP_SELECT_VERSION: Final = "1.1.0"
"""The one `card.select` version whose cuts `card.trim` and a labelled `card.extend` are asked about
(v1-e09-t56).

Both are measured on that version's cuts, which prod makes, and on no other's. A cut another version made,
a typed one included, is given neither."""

EXTEND_LABELS_FROM_VERSION: Final = "2.0.0"
"""The first `card.extend` version that labels each part it passes (v1-e09-t56).

From it on, a second look is given only to a cut `card.select` :data:`SECOND_STEP_SELECT_VERSION` named as one
passage, and `card.trim` only to one it named as several, so no cut is given both. The answer is a
:class:`~debate_core.evidence.selection_contract.LabelledCutExtension`, whose labels can stop the cut short of
its numbers. An earlier version looks at every cut and answers with two numbers."""

SECOND_STEP_MAX_TOKENS: Final = 2048
"""The output limit of a `card.trim`, a `card.select_again` or a labelled `card.extend` call, and of its
repair (the PM's rulings of 2026-12-25, 26 and 27).

An answer is a few labels and numbers, or a selection: the longest saved one was 1,217 tokens.
The route's own limit is eight times this, and the budget guard holds the whole of it against a cut's
allowance before each call."""

SELECTION_POLICY: Final = ValidationPolicy(fail_closed=True)
"""Selection and markup are evidence-integrity actions: they fail closed, always."""

_LABELS_NAME_EVIDENCE: Final = "its labels"
"""How a problem tells a model that answers in labels to name evidence."""

_NO_ANSWER: Final = (
    BudgetExceededError,
    UnpricedModelError,
    UnreadableUsageLog,
    ProviderError,
    OutOfTimeError,
)
"""What a second question may be refused by and still leave the first answer to deliver."""

SELECTION_TASK_CLASS: Final = TaskClass.COMPLEX_REASONING
"""The task class both prompts declare and are routed as."""


@dataclass(frozen=True)
class MarkupOutcome:
    """A markup answer as kept, with its underline shares (v1-e09-t13).

    The shares are measured from `card.markup` :data:`MARKUP_SHARE_CHECK_FROM_VERSION` on, and are None
    before it or for a selection with no words. They are what a run records beside its cards; nothing
    stores them.
    """

    generated: GeneratedCardMarkup
    """The kept answer: the first, or the corrective re-prompt's when it is nearer the band."""
    first_share: float | None
    """The first answer's underline share, as kept after the snap and merge."""
    kept_share: float | None
    """The kept answer's underline share."""
    reprompted: bool
    """Whether `card.markup` was asked a second time, whichever answer was kept."""


@dataclass(frozen=True)
class _Accepted:
    """An answer the guard accepted, as offsets after the snap and merge, and the call it came from."""

    prompt: ModelPrompt
    """The call asked, never its repair."""
    markup: MarkupSuggestion
    result: StructuredResult[MarkupSuggestion] | StructuredResult[LabelledMarkup]


class CardSelector:
    """Runs `card.select` and `card.markup` over a loaded snapshot, fail-closed and checked."""

    def __init__(
        self,
        guard: StructuredOutputGuard,
        *,
        select_version: str = CARD_SELECT_VERSION,
        markup_version: str = CARD_MARKUP_VERSION,
        typed_select_version: str | None = None,
        extend_version: str | None = None,
        whole_sentences: bool = False,
        trim_version: str | None = None,
        shortens_explanations: bool = True,
        mark_again_version: str | None = None,
        select_again_version: str | None = None,
    ) -> None:
        """`select_version` selects a card whose type is not known; `typed_select_version`, when set, one of
        a type it guides (`v1-e09-t17`, the PM's ruling Q18 A, and `v1-e09-t34`): :func:`guided_card_types`
        says which those are. It must read the type: a version before
        :data:`CARD_TYPE_FROM_VERSION` raises `ValueError` here, before any call. So does a labelled
        `markup_version` bound to no sentence rule, or to one this build does not split by.

        `extend_version`, when set, gives a cut a second look with that version of `card.extend`
        (v1-e09-t46), which may lengthen it: every cut before :data:`EXTEND_LABELS_FROM_VERSION`, and from it
        on only a cut of one passage that `card.select` :data:`SECOND_STEP_SELECT_VERSION` made (v1-e09-t56),
        so `ValueError` is raised here for another `select_version`. None, the default, asks nothing and
        changes nothing: no composition root sets it, since moving dev or prod is the PM's to rule.

        `whole_sentences` grows each underline of an accepted markup answer to its whole sentence
        (:meth:`~debate_core.evidence.labelled_passages.LabelledPassages.grown_to_sentences`, v1-e09-t45).
        Off, the default, changes nothing: `debate_cli` turns it on for dev's
        `models.card_markup_whole_sentences`, and prod's settings refuse that. It needs a labelled
        `markup_version`, whose sentence rule it grows by; any other raises `ValueError` here. So does a
        version in :data:`MARKUP_FOR_WHOLE_SENTENCES` with this off (v1-e09-t54).

        `trim_version`, when set, asks that version of `card.trim` where the argument starts and ends in a
        cut that joined several passages (v1-e09-t56), and may shorten it. None, the default, is off in
        the same way. It is measured with `card.select` :data:`SECOND_STEP_SELECT_VERSION` alone and not
        beside a second look, so `ValueError` is raised here for another `select_version` or for both.

        `mark_again_version`, when set, asks that version of `card.mark_again` once about a cut whose
        accepted markup underlines every word, and leaves `whole_sentences` off for a card it would fill
        (v1-e09-t58). None, the default, asks, measures and leaves off nothing, at any `markup_version`.

        `select_again_version`, when set, asks that version of `card.select_again` once about a selection
        whose passages lie far apart, at any `card.select` version (v1-e09-t73). None, the default, asks
        nothing. It is not measured beside a second look or a trim, so either with it raises `ValueError`.

        `shortens_explanations`, off, repairs an answer whose only fault is a long explanation, as every
        build before v1-e09-t62 did. The evaluation alone turns it off, to replay a report made then."""
        if (
            extend_version is not None
            and labels_what_it_passes(extend_version)
            and select_version != SECOND_STEP_SELECT_VERSION
        ):
            raise ValueError(
                f"{CARD_EXTEND_PROMPT_ID} {extend_version} is asked about cuts of {CARD_SELECT_PROMPT_ID} "
                f"{SECOND_STEP_SELECT_VERSION}, not {select_version}"
            )
        if trim_version is not None and select_version != SECOND_STEP_SELECT_VERSION:
            raise ValueError(
                f"{CARD_TRIM_PROMPT_ID} is asked about cuts of {CARD_SELECT_PROMPT_ID} "
                f"{SECOND_STEP_SELECT_VERSION}, not {select_version}"
            )
        if trim_version is not None and extend_version is not None:
            raise ValueError(f"a cut is given {CARD_EXTEND_PROMPT_ID} or {CARD_TRIM_PROMPT_ID}, not both")
        if select_again_version is not None and (extend_version is not None or trim_version is not None):
            raise ValueError(
                f"a cut is given {CARD_SELECT_AGAIN_PROMPT_ID}, or {CARD_EXTEND_PROMPT_ID} or "
                f"{CARD_TRIM_PROMPT_ID}, not both"
            )
        if typed_select_version is not None and not takes_card_type(typed_select_version):
            raise ValueError(_reads_no_card_type(typed_select_version))
        rule = markup_sentence_rule(markup_version)
        if rule is not None and rule != SENTENCE_RULE_VERSION:
            raise ValueError(
                f"{CARD_MARKUP_PROMPT_ID} {markup_version} is shown with sentence rule {rule}, and "
                f"this build splits by rule {SENTENCE_RULE_VERSION}"
            )
        self._guard = guard
        self._shortens_explanations = shortens_explanations
        self._select_version = select_version
        self._markup_version = markup_version
        self._typed_select_version = typed_select_version
        self._extend_version = extend_version
        if whole_sentences and rule is None:
            raise ValueError(
                f"{CARD_MARKUP_PROMPT_ID} {markup_version} names no sentence, so its underlining cannot be "
                "grown to whole ones"
            )
        if markup_version in MARKUP_FOR_WHOLE_SENTENCES and not whole_sentences:
            raise ValueError(
                f"{CARD_MARKUP_PROMPT_ID} {markup_version} is written for underlining that grows to whole "
                "sentences, and that step is off"
            )
        self._whole_sentences = whole_sentences
        self._trim_version = trim_version
        self._mark_again_version = mark_again_version
        self._select_again_version = select_again_version
        self._guided = (
            frozenset[CardType]()
            if typed_select_version is None
            else guided_card_types(guard.prompts, typed_select_version)
        )

    async def select(
        self, loaded: LoadedSnapshot, research_need: str, card_type: CardType | None = None
    ) -> GeneratedCardSelection:
        """Where in `loaded` the evidence for `research_need` is, with a suggested tag.

        `loaded` comes from :meth:`~debate_core.application.snapshot_service.SnapshotService.load`,
        so the text the model is shown is the snapshot's, checked. Raises `ModelOutputError` when
        the answer and its one repair are both unusable.

        From `card.select` :data:`SELECTION_SNAP_FROM_VERSION` on, the accepted answer's passages are
        widened to whole words (:func:`~debate_core.evidence.word_edges.snap_selection`). Then, at every
        version, several passages are joined into one, so nothing between the cut's first and last word is
        left out (:func:`~debate_core.evidence.paragraph_edges.join_passages`, v1-e09-t43, the PM's ruling
        of 2026-12-23), and the cut's start moves back to its first paragraph's first character and its end
        forward to its last paragraph's last one
        (:func:`~debate_core.evidence.paragraph_edges.widen_to_paragraph_edges`, v1-e09-t25, the PM's
        ruling B of 2026-12-17). All of it happens before anything uses the passages: the markup call is
        asked about the joined and moved cut, and the card is cut at it.

        `card_type` is the type the card is cut for, as the debater or the coach gives it, never a
        guess. With a typed version set and a type it guides, the typed version selects; otherwise the
        select version does, as before. The version selecting is sent the type when it reads one
        (:data:`CARD_TYPE_FROM_VERSION` on), null when None; a version that reads none is sent nothing,
        so with no typed version set a type is sent nowhere (Q18 A: unset sends no type).

        With an extend version set, the cut is then given a second look: every cut before
        :data:`EXTEND_LABELS_FROM_VERSION` (:meth:`_look_at_every_cut`), and from it on only one whose answer
        named one passage (:meth:`look_again`). With a trim version set, a cut whose answer named several
        passages is then trimmed at its ends (:meth:`_trim`).

        With a select-again version set, an accepted answer whose passages lie far apart is asked about once
        more before anything is joined (:meth:`_select_again`). One that says its evidence does not support
        the need is not, since no card is made of it (v1-e09-t70).
        """
        numbered = NumberedSnapshot(loaded.normalized)
        words = SnapshotWords(loaded.normalized.text)
        variables: dict[str, JsonValue] = {
            "research_need": _need(research_need),
            "numbered_snapshot": numbered.render(),
        }
        version = self._version_for(card_type)
        if takes_card_type(version):
            variables["card_type"] = None if card_type is None else card_type.value
        prompt = ModelPrompt(prompt_id=CARD_SELECT_PROMPT_ID, prompt_version=version, variables=variables)
        result = await self._guard.generate(
            SELECTION_TASK_CLASS,
            prompt,
            CardSelection,
            policy=SELECTION_POLICY,
            check=lambda selection: _as_output_problems(selection_problems(selection, numbered, words)),
            explanation=self._long_explanation(words),
        )
        selection = result.output
        if snaps_selection(version):
            selection = snap_selection(selection, numbered)
        shortened_from, selected_again = result.explanation_shortened_from, None
        if (
            self._select_again_version is not None
            and selection.tag.need_alignment is not NeedAlignment.TANGENTIAL
            and lie_far_apart(selection, numbered)
        ):
            second, selected_again = await self._select_again(
                self._select_again_version, loaded, prompt, selection
            )
            if second is not None:
                selection, shortened_from = second
        chosen = selection
        touch = passages_touch(selection, numbered, loaded.normalized.text)
        selection, joined = join_passages(selection, numbered)
        selection = widen_to_paragraph_edges(selection, numbered)
        second_look = None
        if self._extend_version is not None and labels_what_it_passes(self._extend_version):
            if version == SECOND_STEP_SELECT_VERSION and len(result.output.passages) == 1:
                selection, second_look = await self.look_again(
                    self._extend_version, loaded, selection, research_need
                )
        elif self._extend_version is not None:
            selection, second_look = await self._look_at_every_cut(
                self._extend_version, loaded, selection, research_need, card_type
            )
        trim = None
        if (
            self._trim_version is not None
            and version == SECOND_STEP_SELECT_VERSION
            and len(result.output.passages) > 1
        ):
            selection, trim = await self._trim(self._trim_version, loaded, selection, research_need)
        return GeneratedCardSelection(
            snapshot_id=loaded.snapshot.snapshot_id,
            selection=selection,
            characters_joined=joined,
            joined_passages_touch=touch,
            joins_distant_parts=joins_distant_parts(chosen, selection, numbered),
            metadata=result.metadata.with_inputs(
                snapshot_ids=[loaded.snapshot.snapshot_id], retrieval_ids=()
            ),
            second_look=second_look,
            trim=trim,
            selected_again=selected_again,
            rationale_shortened_from=shortened_from,
        )

    async def _select_again(
        self, version: str, loaded: LoadedSnapshot, asked: ModelPrompt, first: CardSelection
    ) -> tuple[tuple[CardSelection, int | None] | None, SelectedAgain]:
        """The one second answer to `asked`, whose answer was `first`, when it is to be kept, and what became
        of it (v1-e09-t73).

        `card.select_again` sends `asked`'s own request, unchanged, and a note that asks for one passage. The
        answer is accepted by the same rules as the first, after at most one repair, and then judged by
        :func:`~debate_core.evidence.far_passages.judge_second_selection`. The first is kept whole when the
        second is not better, when it and its repair are unusable, when the budget or the provider refuses
        the call, and when the caller's time runs out. With a kept selection comes the length its explanation
        had before code shortened it, if it did.
        """
        numbered = NumberedSnapshot(loaded.normalized)
        text = loaded.normalized.text
        words = SnapshotWords(text)
        carried = self._guard.prompts.render(asked)
        again = ModelPrompt(
            prompt_id=CARD_SELECT_AGAIN_PROMPT_ID,
            prompt_version=version,
            variables={"first_system": carried.system, "first_user": carried.user},
        )
        try:
            result = await self._guard.generate(
                SELECTION_TASK_CLASS,
                again,
                CardSelection,
                ModelParams(max_tokens=SECOND_STEP_MAX_TOKENS),
                policy=SELECTION_POLICY,
                check=lambda selection: _as_output_problems(selection_problems(selection, numbered, words)),
                explanation=self._long_explanation(words),
                repeats=asked,
            )
        except ModelOutputError:
            return None, SelectedAgain(second=SecondSelection.UNUSABLE)
        except _NO_ANSWER:
            return None, SelectedAgain(second=SecondSelection.NOT_GIVEN)
        second = result.output
        if snaps_selection(asked.prompt_version):
            second = snap_selection(second, numbered)
        second = widen_to_paragraph_edges(second, numbered)
        became = judge_second_selection(first, second, numbered, text)
        if became is not SecondSelection.KEPT:
            return None, SelectedAgain(second=became)
        metadata = result.metadata.with_inputs(snapshot_ids=[loaded.snapshot.snapshot_id], retrieval_ids=())
        return (second, result.explanation_shortened_from), SelectedAgain(second=became, metadata=metadata)

    async def _look_at_every_cut(
        self,
        version: str,
        loaded: LoadedSnapshot,
        selection: CardSelection,
        research_need: str,
        card_type: CardType | None,
    ) -> tuple[CardSelection, SecondLook]:
        """`selection`, lengthened when a `card.extend` before :data:`EXTEND_LABELS_FROM_VERSION` finds its
        argument starts earlier or goes on.

        The model is shown the whole snapshot, the need, the card's type when it is known and the cut's
        first and last paragraph, and answers with two paragraph numbers. The cut only ever grows
        (:func:`~debate_core.evidence.cut_extension.lengthened`). When the answer and its repair are both
        unusable the cut stands as it was: a card is never refused for its second look. Any other error is
        raised as from the first call.
        """
        numbered = NumberedSnapshot(loaded.normalized)
        [cut] = selection.passages
        prompt = ModelPrompt(
            prompt_id=CARD_EXTEND_PROMPT_ID,
            prompt_version=version,
            variables={
                "research_need": _need(research_need),
                "card_type": None if card_type is None else card_type.value,
                "first_paragraph": cut.first_paragraph,
                "last_paragraph": cut.last_paragraph,
                "numbered_snapshot": numbered.render(),
            },
        )
        look = SecondLook(first_paragraph=cut.first_paragraph, last_paragraph=cut.last_paragraph)
        try:
            result = await self._guard.generate(
                SELECTION_TASK_CLASS,
                prompt,
                CutExtension,
                policy=SELECTION_POLICY,
                check=lambda answer: _as_output_problems(extension_problems(answer, selection, numbered)),
            )
        except ModelOutputError:
            return selection, look
        metadata = result.metadata.with_inputs(snapshot_ids=[loaded.snapshot.snapshot_id], retrieval_ids=())
        return lengthened(selection, result.output), look.model_copy(update={"metadata": metadata})

    async def look_again(
        self, version: str, loaded: LoadedSnapshot, selection: CardSelection, research_need: str
    ) -> tuple[CardSelection, SecondLook]:
        """`selection`, a cut of one passage, lengthened as a labelled `card.extend` answers (v1-e09-t56).

        The model is shown the need, the whole snapshot and the cut's first and last paragraph. It labels each
        part it passes on the way out from the cut, then gives the whole card's two ends. The cut only ever
        grows, and where a number and the labels disagree the labels set that end
        (:func:`~debate_core.evidence.cut_extension.read_labels`). When the answer and its repair are both
        unusable, one cut off at :data:`SECOND_STEP_MAX_TOKENS` included, the cut stands as it was. Any other
        error is raised as from the first call.

        Public so that the evaluation can give it a cut `card.select` did not make: the coach's own.
        """
        numbered = NumberedSnapshot(loaded.normalized)
        [cut] = selection.passages
        prompt = ModelPrompt(
            prompt_id=CARD_EXTEND_PROMPT_ID,
            prompt_version=version,
            variables={
                "research_need": _need(research_need),
                "first_paragraph": cut.first_paragraph,
                "last_paragraph": cut.last_paragraph,
                "numbered_snapshot": numbered.render(),
            },
        )
        look = SecondLook(first_paragraph=cut.first_paragraph, last_paragraph=cut.last_paragraph)
        try:
            result = await self._guard.generate(
                SELECTION_TASK_CLASS,
                prompt,
                LabelledCutExtension,
                ModelParams(max_tokens=SECOND_STEP_MAX_TOKENS),
                policy=SELECTION_POLICY,
                check=lambda answer: _as_output_problems(extension_problems(answer, selection, numbered)),
            )
        except ModelOutputError:
            return selection, look
        read = read_labels(result.output, selection, numbered)
        metadata = result.metadata.with_inputs(snapshot_ids=[loaded.snapshot.snapshot_id], retrieval_ids=())
        return lengthened(selection, read.ends), look.model_copy(
            update={
                "metadata": metadata,
                "overruled": read.overruled,
            }
        )

    async def _trim(
        self, version: str, loaded: LoadedSnapshot, selection: CardSelection, research_need: str
    ) -> tuple[CardSelection, TrimLook]:
        """`selection`, a joined cut, from where `card.trim` finds its argument starts to where it ends.

        The model is shown the need and the cut's own paragraphs, not the rest of the article, which a trim
        cannot use, and not which passages were named first. Code keeps one run of whole paragraphs inside
        the cut (:func:`~debate_core.evidence.cut_trim.trimmed`) and looks at no length. When the answer and
        its repair are both unusable, one cut off at :data:`SECOND_STEP_MAX_TOKENS` included, the cut stands
        whole: a card is never refused for its trim. Any other error is raised as from the first call.
        """
        numbered = NumberedSnapshot(loaded.normalized)
        [cut] = selection.passages
        prompt = ModelPrompt(
            prompt_id=CARD_TRIM_PROMPT_ID,
            prompt_version=version,
            variables={
                "research_need": _need(research_need),
                "first_paragraph": cut.first_paragraph,
                "last_paragraph": cut.last_paragraph,
                "numbered_passages": numbered.render(range(cut.first_paragraph, cut.last_paragraph + 1)),
            },
        )
        look = TrimLook(first_paragraph=cut.first_paragraph, last_paragraph=cut.last_paragraph)
        try:
            result = await self._guard.generate(
                SELECTION_TASK_CLASS,
                prompt,
                CutTrim,
                ModelParams(max_tokens=SECOND_STEP_MAX_TOKENS),
                policy=SELECTION_POLICY,
                check=lambda answer: _as_output_problems(trim_problems(answer, selection)),
            )
        except ModelOutputError:
            return selection, look
        metadata = result.metadata.with_inputs(snapshot_ids=[loaded.snapshot.snapshot_id], retrieval_ids=())
        return trimmed(selection, result.output), look.model_copy(update={"metadata": metadata})

    def _long_explanation(self, words: SnapshotWords) -> LongExplanation | None:
        """The rule for an answer whose only fault is its explanation's length; None when it is left out."""
        if not self._shortens_explanations:
            return None
        return LongExplanation(
            field="rationale",
            shorten=shorten_explanation,
            usable=lambda explanation: words.quoted_run(explanation) is None,
        )

    def _version_for(self, card_type: CardType | None) -> str:
        """The card.select version that selects a card of `card_type`: the typed one for a type it guides,
        when it is set; otherwise the select version. A type it reads and has no paragraph for would be
        sent the untyped text under a version no golden card measured for it (v1-e09-t34, ruling 6)."""
        if self._typed_select_version is not None and card_type in self._guided:
            return self._typed_select_version
        return self._select_version

    async def mark_up(
        self, loaded: LoadedSnapshot, selected: GeneratedCardSelection, research_need: str
    ) -> GeneratedCardMarkup:
        """What to underline and highlight in `selected`: :meth:`mark_up_measured`'s kept answer."""
        return (await self.mark_up_measured(loaded, selected, research_need)).generated

    async def mark_up_measured(
        self, loaded: LoadedSnapshot, selected: GeneratedCardSelection, research_need: str
    ) -> MarkupOutcome:
        """What to underline and highlight in `selected`, which was made from `loaded`, with its shares.

        The model is shown only the paragraphs the selection touches, numbered as in the whole
        snapshot, and the selection's passages as numbers. Raises `ValueError` when `selected` is
        from another snapshot, and `ModelOutputError` when the answer and its repair are unusable.

        From `card.markup` :data:`MARKUP_SNAP_AND_MERGE_FROM_VERSION` on, the guard judges each answer
        with its spans widened to whole words and its overlapping and touching same-style spans then
        joined, and that answer is what is kept. The one exception is the PM's ruling B of 2026-12-10:
        a first answer whose own spans overlap is repaired as before, because on v1-e09-t09's cards the
        repair answers covered more of the coach's read stretches. The repair answer, overlapping or
        not, is then snapped and joined like any other, so no card is refused for an overlap. When the
        snapped and joined answer still has a problem, the repair is sent the
        problems of the model's own answer, as an earlier version sends them: their span numbers are the
        ones the model wrote, and a recorded repair call is asked again word for word. Should the model's
        own answer pass where the snapped one does not (a span widened past a selection that is not on
        word edges, as a `card.select` 1.0.0 selection may be), the model's answer is kept as given. An
        answer from an earlier version is used exactly as answered.

        From `card.markup` :data:`MARKUP_SHARE_CHECK_FROM_VERSION` on, the kept answer's underline share
        (:func:`~debate_core.evidence.underline_share.underline_share`) is measured. Outside the band
        (25-60%, edges inside), `card.markup` is asked once more, with the share as a whole percent and
        the answer's spans; it is the same prompt, so it takes the same route and the same guard. Its
        answer is kept only when the guard accepts it and its share is nearer the band than the first's
        (the PM's rulings Q1 and Q8 of 2026-12-15, v1-e09-t13). When the second answer is unusable
        (`ModelOutputError`), the first, which passed, is kept: a card is never refused for its density.
        Any other error is raised as from the first call.

        From `card.markup` :data:`MARKUP_LABELS_FROM_VERSION` on, the model is shown labelled sentences and
        numbered words instead, and answers with their numbers (v1-e09-t18). They become offsets before any
        of the above, so the guard, the snap, the merge and ruling B apply to them as to any answer, and the
        problems a repair is sent name spans by label. A number that was not shown is such a problem.

        With a mark-again version set (v1-e09-t58), an accepted answer that underlines every word of the cut
        (:func:`~debate_core.evidence.underline_share.underlines_every_word`) is asked about once more, by
        `card.mark_again`: this call's own request, unchanged, and a note that every word was underlined.
        The accepted answer may be a repair's, or one whose long explanation was shortened, and the second
        is accepted by the same rules. It is kept when it leaves a word without underlining. When it does
        not, when it and its repair are unusable, when the budget or the provider refuses the call, and when
        the caller's time runs out (:class:`~debate_core.application.errors.OutOfTimeError`), the first is
        kept whole. A version that checks its share has asked its second question already, so it is asked no
        other. Whole sentences are judged last, on the answer kept: when growing them would underline every
        word, the model's own underlining stands.
        """
        snapshot_id = loaded.snapshot.snapshot_id
        if selected.snapshot_id != snapshot_id:
            raise ValueError(f"the selection is from snapshot {selected.snapshot_id}, not {snapshot_id}")
        selection = selected.selection
        numbered = NumberedSnapshot(loaded.normalized)
        words = SnapshotWords(loaded.normalized.text)
        passages = [
            {
                "first_paragraph": passage.first_paragraph,
                "last_paragraph": passage.last_paragraph,
                "start_offset": passage.start_offset,
                "end_offset": (
                    passage.end_offset
                    if passage.end_offset is not None
                    else numbered.paragraph_length(passage.last_paragraph)
                ),
            }
            for passage in selection.passages
        ]
        touched = {
            number
            for passage in selection.passages
            for number in range(passage.first_paragraph, passage.last_paragraph + 1)
        }
        labelled = (
            LabelledPassages(numbered, selection) if markup_sentence_rule(self._markup_version) else None
        )
        variables: dict[str, JsonValue] = {
            "research_need": _need(research_need),
            "tag": selection.tag.text,
            "passages": json.dumps(passages, indent=2) if labelled is None else labelled.passages(),
            "numbered_passages": numbered.render(touched) if labelled is None else labelled.render(),
        }
        checks_share = _checks_share(self._markup_version)
        tidies = _snaps_and_merges(self._markup_version)

        def tidied(markup: MarkupSuggestion) -> MarkupSuggestion | None:
            """The answer snapped and joined, when that changes it and the guard accepts it."""
            if not tidies:
                return None
            changed = merge_same_style_spans(snap_markup(markup, numbered))
            if changed is markup or markup_problems(changed, selection, numbered, words):
                return None
            return changed

        def usable(
            markup: MarkupSuggestion, attempt: int, own: Sequence[GuardProblem]
        ) -> tuple[OutputProblem, ...]:
            repaired_as_before = attempt == 1 and any(
                problem.type is GuardProblemType.OVERLAPPING_SAME_STYLE for problem in own
            )
            if not repaired_as_before and tidied(markup) is not None:
                return ()
            return _as_output_problems(own)

        def check(markup: MarkupSuggestion, attempt: int) -> tuple[OutputProblem, ...]:
            return usable(markup, attempt, markup_problems(markup, selection, numbered, words))

        def check_labels(
            shown: LabelledPassages, answer: LabelledMarkup, attempt: int
        ) -> tuple[OutputProblem, ...]:
            resolved = shown.resolve(answer)
            if resolved.markup is None:
                quoted = quoted_text_problems(answer, words, evidence_named_by=_LABELS_NAME_EVIDENCE)
                return _as_output_problems((*resolved.problems, *quoted))
            own = markup_problems(
                resolved.markup,
                selection,
                numbered,
                words,
                named=shown.named(answer),
                evidence_named_by=_LABELS_NAME_EVIDENCE,
            )
            return usable(resolved.markup, attempt, own)

        async def answered(
            prompt: ModelPrompt, repeats: ModelPrompt | None
        ) -> tuple[MarkupSuggestion, StructuredResult[MarkupSuggestion] | StructuredResult[LabelledMarkup]]:
            """The guard's accepted answer as offsets, before the snap and merge, and its call."""
            if labelled is None:
                offsets = await self._guard.generate(
                    SELECTION_TASK_CLASS,
                    prompt,
                    MarkupSuggestion,
                    policy=SELECTION_POLICY,
                    attempt_check=check,
                    explanation=self._long_explanation(words),
                    repeats=repeats,
                )
                return offsets.output, offsets
            numbers = await self._guard.generate(
                SELECTION_TASK_CLASS,
                prompt,
                LabelledMarkup,
                policy=SELECTION_POLICY,
                attempt_check=partial(check_labels, labelled),
                explanation=self._long_explanation(words),
                repeats=repeats,
            )
            markup = labelled.resolve(numbers.output).markup
            assert markup is not None  # check_labels refuses an answer that does not resolve.
            return markup, numbers

        def every_word(markup: MarkupSuggestion) -> bool:
            return underlines_every_word(markup, selection, numbered)

        async def accepted(prompt: ModelPrompt, repeats: ModelPrompt | None = None) -> _Accepted:
            markup, result = await answered(prompt, repeats)
            return _Accepted(prompt, tidied(markup) or markup, result)

        async def ask(earlier: MarkupSuggestion | None, share: float | None) -> _Accepted:
            asked = dict(variables)
            if checks_share:
                asked["earlier_spans"] = None if earlier is None else _earlier_spans(earlier)
                asked["earlier_underline_percent"] = None if share is None else round(100 * share)
            return await accepted(
                ModelPrompt(
                    prompt_id=CARD_MARKUP_PROMPT_ID, prompt_version=self._markup_version, variables=asked
                )
            )

        async def ask_again(version: str, full: _Accepted) -> tuple[_Accepted | None, SecondAnswer]:
            """The one second answer, when it is to be kept, and what became of it."""
            carried = self._guard.prompts.render(full.prompt)
            again = ModelPrompt(
                prompt_id=CARD_MARK_AGAIN_PROMPT_ID,
                prompt_version=version,
                variables={"first_system": carried.system, "first_user": carried.user},
            )
            try:
                second = await accepted(again, full.prompt)
            except ModelOutputError:
                return None, SecondAnswer.UNUSABLE
            except _NO_ANSWER:
                return None, SecondAnswer.NOT_GIVEN
            if every_word(second.markup):
                return None, SecondAnswer.EVERY_WORD_AGAIN
            return second, SecondAnswer.KEPT

        def provenance(answer: _Accepted) -> SourcedArtifactMetadata:
            return answer.result.metadata.with_inputs(snapshot_ids=[snapshot_id], retrieval_ids=())

        def generated(
            first: _Accepted, second: _Accepted | None = None, became: SecondAnswer | None = None
        ) -> GeneratedCardMarkup:
            """The answer kept, `second` when there is one, grown to whole sentences when that is on."""
            answer = second or first
            kept, left_off = answer.markup, False
            measures = self._mark_again_version is not None
            if labelled is not None and self._whole_sentences:
                grown = labelled.grown_to_sentences(kept)
                left_off = measures and every_word(grown) and not every_word(kept)
                kept = kept if left_off else grown
            return GeneratedCardMarkup(
                snapshot_id=snapshot_id,
                markup=kept,
                metadata=provenance(first),
                rationale_shortened_from=answer.result.explanation_shortened_from,
                marked_again=(
                    None
                    if became is None
                    else MarkedAgain(second=became, metadata=None if second is None else provenance(second))
                ),
                every_word_underlined=measures and every_word(kept),
                whole_sentences_left_off=left_off,
            )

        answer = await ask(None, None)
        if not checks_share:
            second, became = None, None
            if self._mark_again_version is not None and every_word(answer.markup):
                second, became = await ask_again(self._mark_again_version, answer)
            return MarkupOutcome(
                generated(answer, second, became), first_share=None, kept_share=None, reprompted=False
            )
        first = generated(answer)
        first_share = underline_share(first.markup, selection, numbered)
        if first_share is None or distance_from_band(first_share) == 0:
            return MarkupOutcome(first, first_share=first_share, kept_share=first_share, reprompted=False)
        try:
            second = generated(await ask(first.markup, first_share))
        except ModelOutputError:
            return MarkupOutcome(first, first_share=first_share, kept_share=first_share, reprompted=True)
        second_share = underline_share(second.markup, selection, numbered)
        if second_share is not None and distance_from_band(second_share) < distance_from_band(first_share):
            return MarkupOutcome(second, first_share=first_share, kept_share=second_share, reprompted=True)
        return MarkupOutcome(first, first_share=first_share, kept_share=first_share, reprompted=True)


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def guided_card_types(prompts: PromptCatalog, version: str) -> frozenset[CardType]:
    """The card types `card.select` at `version` has guidance for: those whose rendered text differs from
    the text sent with no type. Read from the prompt itself, so a version that adds a type's paragraph needs
    no list changed (v1-e09-t34, the PM's ruling 5)."""
    if not takes_card_type(version):
        return frozenset()

    def text(card_type: CardType | None) -> RenderedPrompt:
        variables: dict[str, JsonValue] = {
            "research_need": "need",
            "numbered_snapshot": "[P1] text",
            "card_type": None if card_type is None else card_type.value,
        }
        return prompts.render(
            ModelPrompt(prompt_id=CARD_SELECT_PROMPT_ID, prompt_version=version, variables=variables)
        )

    untyped = text(None)
    return frozenset(card_type for card_type in CardType if text(card_type) != untyped)


def offered_card_types(prompts: PromptCatalog) -> frozenset[CardType]:
    """The card types a web cut may be asked for: those the promoted typed version guides, or none while no
    typed version is promoted. The page that offers them and the worker that cuts them both ask this
    (v1-e09-t34, v1-e42-t04)."""
    version = CARD_SELECT_TYPED_VERSION
    return frozenset() if version is None else guided_card_types(prompts, version)


def takes_card_type(select_version: str) -> bool:
    """Whether `card.select` at `select_version` reads the card's type (:data:`CARD_TYPE_FROM_VERSION`)."""
    return _version_key(select_version) >= _version_key(CARD_TYPE_FROM_VERSION)


def _reads_no_card_type(select_version: str) -> str:
    return (
        f"{CARD_SELECT_PROMPT_ID} {select_version} reads no card type; "
        f"{CARD_TYPE_FROM_VERSION} is the first version that does"
    )


def labels_what_it_passes(extend_version: str) -> bool:
    """Whether `card.extend` at `extend_version` labels each part it passes
    (:data:`EXTEND_LABELS_FROM_VERSION`)."""
    return _version_key(extend_version) >= _version_key(EXTEND_LABELS_FROM_VERSION)


def snaps_selection(select_version: str) -> bool:
    """Whether a selection answered by `card.select` at `select_version` is widened to whole words."""
    return _version_key(select_version) >= _version_key(SELECTION_SNAP_FROM_VERSION)


def markup_snap_and_merge_revision(markup_version: str) -> str | None:
    """The revision of the snap and merge applied to `card.markup` answers at `markup_version`, or None."""
    return MARKUP_SNAP_AND_MERGE_REVISION if _snaps_and_merges(markup_version) else None


def _snaps_and_merges(markup_version: str) -> bool:
    """Whether an answer from `card.markup` at `markup_version` is snapped to whole words and merged."""
    return _version_key(markup_version) >= _version_key(MARKUP_SNAP_AND_MERGE_FROM_VERSION)


def _need(research_need: str) -> str:
    if not research_need.strip():
        raise ValueError("a research need must say what the card is for")
    return research_need


def _as_output_problems(problems: Sequence[GuardProblem]) -> tuple[OutputProblem, ...]:
    return tuple(
        OutputProblem(loc=problem.loc, type=problem.type.value, msg=problem.msg) for problem in problems
    )


def _checks_share(markup_version: str) -> bool:
    """Whether an answer from `card.markup` at `markup_version` has its underline share checked: 1.3.0 up
    to the labelled versions, which come from 1.1.0."""
    return (
        _version_key(MARKUP_SHARE_CHECK_FROM_VERSION)
        <= _version_key(markup_version)
        < _version_key(MARKUP_LABELS_FROM_VERSION)
    )


def markup_sentence_rule(markup_version: str) -> str | None:
    """The sentence rule `card.markup` at `markup_version` is shown with, or None for one that names
    offsets. A labelled version :data:`MARKUP_SENTENCE_RULES` does not bind raises `ValueError`."""
    if _version_key(markup_version) < _version_key(MARKUP_LABELS_FROM_VERSION):
        return None
    rule = MARKUP_SENTENCE_RULES.get(markup_version)
    if rule is None:
        raise ValueError(f"{CARD_MARKUP_PROMPT_ID} {markup_version} names no sentence rule")
    return rule


def _earlier_spans(markup: MarkupSuggestion) -> str:
    """The spans of an earlier answer for a corrective re-prompt: paragraph, offsets and style, no text."""
    return json.dumps(
        [
            {
                "paragraph": span.paragraph,
                "start_offset": span.start_offset,
                "end_offset": span.end_offset,
                "style": span.style.value,
            }
            for span in markup.spans
        ],
        indent=2,
    )
