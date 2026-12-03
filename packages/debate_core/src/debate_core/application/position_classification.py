"""PositionClassificationService: one caselist's sections and cards placed under its topic's positions.

Stage one is `v1-e32-t02-position-classification`'s deterministic matcher. Stage two, when the service
is built with a :class:`~debate_core.application.landscape_model_stage.ModelClassificationStage`
(`v1-e32-t07`), asks a model about the cards stage one left unplaced or placed below the review
threshold, and only those: never a section, a card placed at or above the threshold, or one the coach
ruled names no position. Without a stage no model is called, and an item the matcher cannot place goes
to the review queue and is reported as Unclassified by `v1-e32-t03`.

One run, over a :class:`~debate_core.application.landscape_seeding.SeedReading` (the caselist's
parsed sources on the topic, with their disclosing teams):

1. reads the topic's merged taxonomy and the coach's overrides from the
   :class:`~debate_core.application.ports.taxonomy_repository.TaxonomyRepository`;
2. reads every section and card (:func:`~debate_core.arguments.landscape.matcher.read_items`);
3. looks each one's :class:`~debate_core.application.ports.classification_store.ClassificationKey`
   up in the caselist's cache, and places only what is not there
   (:meth:`~debate_core.arguments.landscape.matcher.PositionMatcher.place`). A cached result is
   checked against the taxonomy's active ids before it is used, and placed again if it fails, so an
   edit made without a version bump cannot bring back an id that is gone;
4. with a model stage, looks each card that needs review up under its stage-one key with the stage's
   prompt id, prompt version and route's model instead of `none` (the model since `v1-e32-t66`, so a
   routing file naming another model asks again), and sends the stage only the keys not cached there,
   once per key.
   A MODEL result that places a card replaces stage one's for it; one that places nothing (a refused
   answer) is cached so the card is not asked about again under that prompt version, and stage one's
   result stands;
5. writes the cache back when anything changed, keeping every other topic's results and dropping this
   topic's results under any other taxonomy version and, with a model stage, its own prompt's results
   under any other version of it: a prompt version bump misses only that prompt's MODEL results;
6. builds the review queue from the items nothing placed or placed below the threshold, and writes its
   CSV to the data directory. Beside it, it writes the placements listing (`v1-e32-t64`,
   :mod:`~debate_core.arguments.landscape.placements`): every heading that places something, or that the
   coach ruled names no position, so a confident but wrong placement can be corrected through the same
   decisions. The queue's file is the same with the listing as without it. Built with a
   :class:`~debate_core.application.review_queue_order.ReviewQueueOrdering` (`v1-e32-t26`), it orders
   the queue by the local proxy model's confidence when the caselist has a model that stands, with its
   suggestions, and otherwise leaves it in today's order; either way the run carries one line saying
   which and why. The model reads only the queued cards and places none of them: every classification
   and count is the same with it or without it.

It returns every item's :class:`~debate_core.domain.landscape_classification.PositionClassification`
for the report, with counts for the run's summary. Each result, stage one's or the model's, takes its role
from its own file's side as it is returned (:func:`~debate_core.arguments.landscape.side_role.on_own_side`,
`v1-e32-t49`): an item in a file disclosed only on its position's own side reads it, whatever its answer
heading or the model's stance says. The cache keeps the role stage one or the model gave, since items read
alike in files on different sides share a key.
"""

from __future__ import annotations

import dataclasses
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Final

from pydantic import ValidationError

from debate_core.application.errors import ProviderError
from debate_core.application.landscape_model_stage import (
    ModelClassificationStage,
    ModelStageOutcome,
    scrubbed_cite,
)
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.ports.classification_store import (
    CachedClassification,
    ClassificationKey,
    ClassificationStore,
)
from debate_core.application.ports.taxonomy_repository import TaxonomyRepository
from debate_core.application.review_queue_order import ReviewQueueOrdering
from debate_core.arguments.landscape.matcher import MatchItem, PositionMatcher, read_items
from debate_core.arguments.landscape.model_stage import ModelCandidate, places_nothing, sent_headings
from debate_core.arguments.landscape.placements import (
    PlacedItem,
    PlacementListing,
    build_placement_listing,
    placed_item,
)
from debate_core.arguments.landscape.queue_order import (
    Prediction,
    QueueOrderModel,
    card_features,
    order_review_queue,
    row_scores,
)
from debate_core.arguments.landscape.review_queue import (
    DEFAULT_MINIMUM_REVIEW_TEAMS,
    DEFAULT_REVIEW_THRESHOLD,
    QueuedItem,
    ReviewQueue,
    build_review_queue,
    needs_review,
)
from debate_core.arguments.landscape.seeding import SeedCard, SeedSource
from debate_core.arguments.landscape.side_role import on_own_side
from debate_core.arguments.landscape.source_headings import CaselistNames
from debate_core.arguments.landscape.tag_scrub import DisclosedNames, card_tag, code_words
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_classification import (
    DETERMINISTIC_PROMPT_VERSION,
    ClassificationResult,
    ItemKind,
    PositionClassification,
    checked_against,
)

__all__ = [
    "DECIDED_NO_POSITION",
    "UNPLACED",
    "ClassificationCounts",
    "ClassificationRun",
    "PositionClassificationService",
    "model_candidate",
]

UNPLACED: Final = "UNPLACED"
"""The count key of an item nothing placed."""

DECIDED_NO_POSITION: Final = "OVERRIDE_NO_POSITION"
"""The count key of an item every heading over which the coach ruled names no position."""


def _count_key(result: ClassificationResult) -> str:
    if result.method is None:
        return UNPLACED
    if result.position_id is None:
        return DECIDED_NO_POSITION
    return result.method.value


@dataclass(frozen=True, slots=True)
class ClassificationCounts:
    """What one run read, placed, looked up and queued."""

    sources: int
    sections: int
    cards: int
    cards_by_method: dict[str, int]
    """Cards by method, plus :data:`UNPLACED` and :data:`DECIDED_NO_POSITION`."""
    sections_by_method: dict[str, int]
    cards_counted: int
    """Cards under a position at or above the review threshold: what a report counts."""
    cards_below_threshold: int
    lookups: int
    """Distinct cache keys looked up: items read alike are looked up once."""
    hits: int
    misses: int
    """Keys placed by the matcher in this run: not cached, or cached under an id that is gone."""
    refused_cached: int
    """Of the misses, cached results that named an id the taxonomy no longer counts under."""
    cache_written: bool
    model_items: int = 0
    """Cards (one per fingerprint) the model was asked about in this run; in a dry run, would be."""
    model_calls: int = 0
    """Model calls this run made, repairs included."""
    model_candidates: int = 0
    """Cards (one per fingerprint) needing review with no MODEL result cached under this prompt version."""
    model_hits: int = 0
    """Cards (one per fingerprint) needing review whose MODEL result was cached under this prompt version."""
    model_held_back: int = 0
    """Candidates over the run's `max_model_items`, left for a later run."""
    model_refused: dict[str, int] = field(default_factory=dict[str, int])
    """Answers this run that placed nothing, by reason."""
    model_input_tokens: int = 0
    model_output_tokens: int = 0
    """Tokens of the calls whose answers were used, as the router reported them."""
    model_interrupted_by: ProviderError | None = None
    """The router error that stopped the model stage; None when it ran to the end or never ran."""

    @property
    def model_interrupted(self) -> str | None:
        """The class of :attr:`model_interrupted_by`; None when the stage ran to the end or never ran."""
        return type(self.model_interrupted_by).__name__ if self.model_interrupted_by is not None else None

    @property
    def hit_rate(self) -> float:
        return self.hits / self.lookups if self.lookups else 1.0


@dataclass(frozen=True, slots=True)
class ClassificationRun:
    caselist: str
    topic_id: str
    taxonomy_version: str
    prompt_version: str
    classifications: tuple[PositionClassification, ...] = field(repr=False)
    review_queue: ReviewQueue = field(repr=False)
    review_queue_location: str = field(repr=False)
    counts: ClassificationCounts
    review_queue_order: str | None = None
    """The one line on the queue's order: by the local proxy model, or today's and why (`v1-e32-t26`);
    None when the service was built without a :class:`ReviewQueueOrdering`."""
    review_queue_ordered: bool = False
    """Whether the local proxy model ordered the queue."""
    placements: PlacementListing = field(kw_only=True, repr=False)
    """Every heading that places something or is ruled none, for the coach to correct (`v1-e32-t64`)."""
    placements_location: str = field(kw_only=True, repr=False)


class PositionClassificationService:
    """Places a caselist's items under its topic's positions: deterministically, then by model, cached."""

    def __init__(
        self,
        *,
        taxonomies: TaxonomyRepository,
        store: ClassificationStore,
        review_threshold: float = DEFAULT_REVIEW_THRESHOLD,
        minimum_review_teams: int = DEFAULT_MINIMUM_REVIEW_TEAMS,
        model_stage: ModelClassificationStage | None = None,
        queue_order: ReviewQueueOrdering | None = None,
    ) -> None:
        if not 0.0 <= review_threshold <= 1.0:
            raise ValueError(f"the review threshold is between 0 and 1; got {review_threshold}")
        self._taxonomies = taxonomies
        self._store = store
        self._threshold = review_threshold
        self._minimum_review_teams = minimum_review_teams
        self._model_stage = model_stage
        self._queue_order = queue_order

    async def classify(self, reading: SeedReading) -> ClassificationRun:
        taxonomy = self._taxonomies.taxonomy(reading.topic_id)
        matcher = PositionMatcher(taxonomy, self._taxonomies.overrides(reading.topic_id))
        names = CaselistNames(reading.caselist_names)
        cached = {entry.key: entry for entry in await self._store.read(reading.caselist)}
        placed: dict[ClassificationKey, ClassificationResult] = {}
        written: dict[ClassificationKey, CachedClassification] = {}
        refused: set[ClassificationKey] = set()
        hits = 0
        read: list[_Read] = []
        for source in reading.sources:
            cards = iter(source.cards)
            for item in read_items(source, names):
                key = ClassificationKey(
                    reading.topic_id,
                    taxonomy.taxonomy_version,
                    matcher.override_digest(item),
                    DETERMINISTIC_PROMPT_VERSION,
                    item.fingerprint,
                )
                result = placed.get(key)
                if result is None:
                    result = _usable(cached.get(key), taxonomy)
                    if result is not None:
                        hits += 1
                    else:
                        if key in cached:
                            refused.add(key)
                        result = matcher.place(item)
                        written[key] = _entry(key, result)
                    placed[key] = result
                card = next(cards) if item.kind is ItemKind.CARD else None
                read.append(_Read(source, item, key, result, card))
        model = await self._model_stage_run(reading, taxonomy, names, read, cached, refused, written)
        classifications: list[PositionClassification] = []
        queued: list[QueuedItem] = []
        queued_reads: list[_Read] = []
        listed: list[PlacedItem] = []
        by_kind: dict[ItemKind, Counter[str]] = {ItemKind.SECTION: Counter(), ItemKind.CARD: Counter()}
        below = counted = 0
        for one in read:
            result = on_own_side(
                taxonomy,
                model.placement(one) or one.result,
                [team.side.value for team in one.source.teams],
            )
            item = one.item
            classifications.append(_classification(item, result))
            listed.append(placed_item(matcher, item, result, one.source.teams))
            by_kind[item.kind][_count_key(result)] += 1
            review = needs_review(result, self._threshold)
            if item.kind is ItemKind.CARD:
                below += review and result.position_id is not None
                counted += not review and result.position_id is not None
            if review:
                queued.append(
                    QueuedItem(
                        source_sha256=one.source.sha256,
                        kind=item.kind,
                        teams=one.source.teams,
                        headings=matcher.undecided_headings(item),
                        tag_candidates=matcher.tag_candidates(item),
                    )
                )
                queued_reads.append(one)
        stage = self._model_stage
        kept = {
            key: entry
            for key, entry in cached.items()
            if key not in refused
            and not (
                entry.topic_id == reading.topic_id
                and (
                    entry.taxonomy_version != taxonomy.taxonomy_version
                    or (
                        stage is not None
                        and entry.key.prompt_id == stage.prompt_id
                        and entry.prompt_version != stage.prompt_version
                    )
                )
            )
            and key not in written
        }
        changed = bool(written) or len(kept) != len(cached)
        if changed:
            await self._store.replace(reading.caselist, [*kept.values(), *written.values()])
        queue = build_review_queue(
            queued, heading_candidates=matcher.heading_candidates, minimum_teams=self._minimum_review_teams
        )
        order: str | None = None
        ordered = False
        if self._queue_order is not None:
            loaded = await self._queue_order.load(reading.caselist, reading.topic_id, taxonomy)
            order = loaded.note
            if loaded.model is not None:
                ordered = True
                predictions = _queue_predictions(loaded.model, queued_reads, matcher, names, reading)
                queue = order_review_queue(queue, row_scores(queued, predictions), loaded.model.suggest_from)
        location = (
            await self._store.write_review_queue(
                reading.caselist, reading.topic_id, queue.rows, suggestions=True
            )
            if ordered
            else await self._store.write_review_queue(reading.caselist, reading.topic_id, queue.rows)
        )
        placements = build_placement_listing(
            listed, heading_candidates=matcher.heading_candidates, minimum_teams=self._minimum_review_teams
        )
        placements_location = await self._store.write_placements(
            reading.caselist, reading.topic_id, placements.rows
        )
        outcome = model.outcome
        return ClassificationRun(
            caselist=reading.caselist,
            topic_id=reading.topic_id,
            taxonomy_version=taxonomy.taxonomy_version,
            prompt_version=stage.prompt_version if stage is not None else DETERMINISTIC_PROMPT_VERSION,
            classifications=tuple(classifications),
            review_queue=queue,
            review_queue_location=location,
            counts=ClassificationCounts(
                sources=len(reading.sources),
                sections=sum(by_kind[ItemKind.SECTION].values()),
                cards=sum(by_kind[ItemKind.CARD].values()),
                cards_by_method=dict(sorted(by_kind[ItemKind.CARD].items())),
                sections_by_method=dict(sorted(by_kind[ItemKind.SECTION].items())),
                cards_counted=counted,
                cards_below_threshold=below,
                lookups=len(placed),
                hits=hits,
                misses=sum(1 for key in written if key.prompt_version == DETERMINISTIC_PROMPT_VERSION),
                refused_cached=sum(
                    1 for key in refused if key.prompt_version == DETERMINISTIC_PROMPT_VERSION
                ),
                cache_written=changed,
                model_items=outcome.sent,
                model_calls=outcome.calls,
                model_candidates=model.candidates,
                model_hits=model.hits,
                model_held_back=outcome.held_back,
                model_refused=dict(outcome.refused),
                model_input_tokens=outcome.input_tokens,
                model_output_tokens=outcome.output_tokens,
                model_interrupted_by=outcome.interrupted_by,
            ),
            review_queue_order=order,
            review_queue_ordered=ordered,
            placements=placements,
            placements_location=placements_location,
        )

    async def _model_stage_run(
        self,
        reading: SeedReading,
        taxonomy: Taxonomy,
        names: CaselistNames,
        read: Sequence[_Read],
        cached: Mapping[ClassificationKey, CachedClassification],
        refused: set[ClassificationKey],
        written: dict[ClassificationKey, CachedClassification],
    ) -> _ModelPlacements:
        """Stage two over the cards stage one left unplaced or below the threshold; nothing without a stage.

        A card's MODEL result is cached under its stage-one key with the stage's prompt version. One
        cached there is used as it is; the rest are asked about, once per key, and what comes back is
        added to `written`.
        """
        stage = self._model_stage
        if stage is None:
            return _ModelPlacements(None, {})
        found: dict[ClassificationKey, ClassificationResult] = {}
        candidates: dict[ClassificationKey, ModelCandidate] = {}
        shared: Counter[ClassificationKey] = Counter()
        hits = 0
        codes = code_words(reading.caselist_names)
        disclosed = DisclosedNames.of_sources(reading.sources)
        for one in read:
            if one.card is None or not needs_review(one.result, self._threshold):
                continue
            key = _model_key(one.key, stage)
            shared[key] += 1
            if key in found or key in candidates:
                continue
            result = _usable(cached.get(key), taxonomy)
            if result is not None:
                found[key] = result
                hits += 1
                continue
            if key in cached:
                refused.add(key)
            candidates[key] = model_candidate(one.source, one.item, one.card, names, codes, disclosed)
        outcome = await stage.run(
            [dataclasses.replace(candidate, cards=shared[key]) for key, candidate in candidates.items()],
            taxonomy=taxonomy,
            caselist=reading.caselist,
            version=reading.version,
            names=names,
            codes=codes,
        )
        for key, candidate in candidates.items():
            result = outcome.results.get(candidate.fingerprint)
            if result is not None:
                found[key] = result
                entry = _entry(key, result)
                written[entry.key] = entry
        return _ModelPlacements(stage, found, outcome=outcome, candidates=len(candidates), hits=hits)


def _queue_predictions(
    model: QueueOrderModel,
    queued: Sequence[_Read],
    matcher: PositionMatcher,
    names: CaselistNames,
    reading: SeedReading,
) -> list[Prediction | None]:
    """The proxy's guess for each queued card, read as t21's feature table reads it; None for a section.

    Cards read alike are scored once.
    """
    codes = code_words(reading.caselist_names)
    scored: dict[tuple[str, ...], Prediction | None] = {}
    found: list[Prediction | None] = []
    for one in queued:
        if one.item.kind is not ItemKind.CARD:
            found.append(None)
            continue
        own = [name for team in one.source.teams for name in team.names if name.strip()]
        tokens = model.tokens(card_features(one.item, own, names, matcher, codes))
        if tokens not in scored:
            scored[tokens] = model.predict(tokens)
        found.append(scored[tokens])
    return found


def model_candidate(
    source: SeedSource,
    item: MatchItem,
    card: SeedCard,
    names: CaselistNames,
    codes: Collection[str],
    disclosed: DisclosedNames,
) -> ModelCandidate:
    """`card` of `source`, read by stage one as `item`, as the model stage is asked about it.

    Its headings lose team-code words, and its tag and short cite are read as words without the
    disclosing teams' names, the caselist's schools or any team code. All three lose every name of
    `disclosed`, every disclosing team's school, code and tournament in the reading (`v1-e32-t40`). The
    excerpt is cut later, from the evidence the stage reads for the cards it keeps, by the same names.
    """
    own = tuple(name for team in source.teams for name in team.names if name.strip())
    return ModelCandidate(
        fingerprint=item.fingerprint,
        source_sha256=source.sha256,
        first_element_index=card.first_element_index or 0,
        headings=sent_headings(item.headings, codes, disclosed),
        tag=card_tag(card.tag, own, names, codes, disclosed),
        short_cite=scrubbed_cite(card.short_cite, own, names, codes, disclosed),
        own_names=own,
        disclosed=disclosed,
    )


@dataclass(frozen=True, slots=True)
class _Read:
    """One item as stage one read and placed it, with its stored card when it is one."""

    source: SeedSource
    item: MatchItem
    key: ClassificationKey
    result: ClassificationResult
    card: SeedCard | None


_NOTHING_ASKED: Final = ModelStageOutcome(results={}, sent=0, held_back=0)


@dataclass(frozen=True, slots=True)
class _ModelPlacements:
    """What stage two found for this run's cards, by their MODEL keys."""

    stage: ModelClassificationStage | None
    results: Mapping[ClassificationKey, ClassificationResult]
    outcome: ModelStageOutcome = _NOTHING_ASKED
    candidates: int = 0
    hits: int = 0

    def placement(self, one: _Read) -> ClassificationResult | None:
        """The MODEL result that places `one`'s card, or None: stage one's result stands."""
        if self.stage is None or one.card is None:
            return None
        result = self.results.get(_model_key(one.key, self.stage))
        if result is None or places_nothing(result):
            return None
        return result


def _model_key(key: ClassificationKey, stage: ModelClassificationStage) -> ClassificationKey:
    """A card's stage-one key as the model stage looks it up and caches it: under the stage's prompt id,
    prompt version and route's model (`v1-e32-t66`), so another prompt or another model is a miss."""
    return key._replace(
        prompt_version=stage.prompt_version, prompt_id=stage.prompt_id, model_id=stage.model_id
    )


def _usable(entry: CachedClassification | None, taxonomy: Taxonomy) -> ClassificationResult | None:
    if entry is None:
        return None
    try:
        return checked_against(taxonomy, entry.result)
    except ValidationError:
        return None


def _entry(key: ClassificationKey, result: ClassificationResult) -> CachedClassification:
    return CachedClassification(
        topic_id=key.topic_id,
        taxonomy_version=key.taxonomy_version,
        override_digest=key.override_digest,
        prompt_version=key.prompt_version,
        item_fingerprint=key.item_fingerprint,
        result=result,
    )


def _classification(item: MatchItem, result: ClassificationResult) -> PositionClassification:
    return PositionClassification(
        item_id=item.item_id,
        item_kind=item.kind,
        source_sha256=item.source_sha256,
        first_element_index=item.first_element_index,
        **result.model_dump(),
    )
