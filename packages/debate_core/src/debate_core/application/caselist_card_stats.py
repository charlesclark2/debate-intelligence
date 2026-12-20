"""The card occurrence table, and the statistics `debate-research caselist cards` prints.

Given the parsed cards of one caselist (JSONL in the `ParsedCard` schema `v1-e31-t03` defines) and
the disclosures the E30 importer recorded, :class:`CaselistCardStatsService` answers two questions:
*where does each card appear*, as a table of
:class:`~debate_core.domain.card_occurrence.CardOccurrence` rows, and *which cards are read most*,
as totals and a ranking of clusters by the number of distinct teams that read them.

## How a card becomes an occurrence

1. Every card is fingerprinted (:mod:`debate_core.evidence.fingerprints`).
2. FULL cards are clustered by near-duplicate text (:mod:`debate_core.evidence.near_duplicates`),
   with the thresholds from `settings.fingerprints`. Short bodies are matched as cuts of the one
   card that contains them (`v1-e31-t08`), where copies of a card that hold one another count as
   one (`v1-e31-t11`).
3. ABBREVIATED and CITE_ONLY cards are linked to one full card's cluster, which may be one of
   several that card was split across; failing that they are grouped with the other abbreviated
   cards that matched no full card; failing that they are left in a cluster of their own
   (:mod:`debate_core.evidence.abbreviated_links`, `v1-e31-t08`).
4. Each card is joined to every disclosure of the file it came from. One file disclosed by two
   teams is two occurrences; the same disclosure carried in three weekly archives is one, whose
   first and last seen snapshots span the three (:attr:`CardOccurrence.occurrence_key`).

A card whose file has no disclosure on record still gets an occurrence, with no school or team, so
it counts as a card but not as a team.

## What the statistics count

* **cards** — distinct card positions: one paragraph range in one file, however many snapshots or
  disclosures it appears under.
* **exact unique** — distinct exact fingerprints.
* **clusters** — distinct cluster ids: the number of *different* cards.
* **duplicate rate** — `1 - clusters / cards`: the share of card positions that repeat a card
  already counted.
* **top clusters** — ranked by distinct teams, then occurrences, then cluster id, so the order is
  total and reproducible.

## Identity, and what is never shown

A cluster's row carries a short cite and a tag, copied exactly from one of its cards, and counts.
Team codes appear only when the caller asks for them (`include_teams`, behind the command's
`--by-team`), and then as school plus team code, never more (`docs/policies/caselist-data-use.md`,
"What a report may show"). Cutter marks are recorded on the occurrence table and never appear in
statistics at all. Nothing in this module logs.
"""

from __future__ import annotations

import hashlib
import json
from array import array
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Final

from pydantic import ValidationError

from debate_core.application.errors import DomainError
from debate_core.application.ports.caselist import CaselistRepository
from debate_core.application.ports.placement_state import (
    PlacedAnchor,
    PlacedBody,
    PlacedCard,
    PlacementState,
)
from debate_core.application.settings import CardFingerprintSettings
from debate_core.domain.card_occurrence import CardOccurrence, ClusterMembership, OccurrenceKey
from debate_core.domain.caselist import Disclosure
from debate_core.domain.debate_files import CardCompleteness, ParsedCard, ParsedDocument
from debate_core.evidence.abbreviated_links import (
    MIN_ANCHOR_WORDS,
    AbbreviationAnchor,
    FullCardWords,
    abbreviation_anchor,
    default_ellipsis_markers,
    group_unmatched_abbreviations,
    link_abbreviated,
    matching_full_cards,
    short_cite_key,
)
from debate_core.evidence.fingerprints import FINGERPRINT_VERSION, card_fingerprint, extract_cutter_mark
from debate_core.evidence.near_duplicates import (
    LSH_BANDS,
    LSH_ROWS_PER_BAND,
    MAX_CONTAINER_CLUSTERS,
    MIN_CUT_SHARE,
    MIN_OVERLAP_SHARE,
    MINHASH_PERMUTATIONS,
    MINHASH_SEED,
    SHINGLE_SIZE,
    SHORT_BODY_SHINGLES,
    BodyWords,
    NearDuplicateThresholds,
    matching_words,
)
from debate_core.evidence.placed_components import BodyPlace, place_bodies

__all__ = [
    "CardPlacement",
    "CardPlacer",
    "CaselistCardReport",
    "CaselistCardStatsService",
    "CardTotals",
    "ClusterPlacement",
    "ClusterSummary",
    "UnreadableParsedCards",
    "fingerprint_thresholds",
    "placement_rules",
    "read_parsed_cards",
]

#: Page size for reading a caselist's disclosures.
_DISCLOSURE_PAGE: Final = 500


def fingerprint_thresholds(settings: CardFingerprintSettings) -> NearDuplicateThresholds:
    """The thresholds as the clusterer takes them, from `settings.fingerprints`.

    Here rather than a method on the settings group, so that `debate_core.application.settings`
    imports nothing from `debate_core.evidence` (`v1-e01-t30`): every module that reads a setting
    used to reach the near-duplicate clusterer through it.
    """
    return NearDuplicateThresholds(
        jaccard=settings.near_duplicate_jaccard, containment=settings.near_duplicate_containment
    )


class UnreadableParsedCards(DomainError):
    """A parsed-card file holds a line that is not a ParsedCard or ParsedDocument.

    Names the file, relative to the directory it was read from, and the line number. Never the
    line's content: it holds evidence text, and possibly a cite with a cutter mark.
    """

    def __init__(self, file: str, line: int, reason: str) -> None:
        self.file = file
        self.line = line
        super().__init__(f"{file} line {line} is not a parsed card: {reason}")


def read_parsed_cards(directory: Path) -> list[ParsedCard]:
    """Every card in the `*.jsonl` files under `directory`, files in sorted path order.

    A line may be one `ParsedCard` or one `ParsedDocument`, whose cards are taken in document
    order. Blank lines are skipped. The parsed card store `caselist parse` writes (`v1-e31-t06`) is
    not read this way: its records leave out disclosure paths, and are read through
    :class:`~debate_core.application.ports.parsed_store.ParsedStore`.
    """
    root = Path(directory)
    cards: list[ParsedCard] = []
    for path in sorted(root.rglob("*.jsonl")):
        relative = path.relative_to(root).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                if isinstance(record, dict) and "cards" in record:
                    cards.extend(ParsedDocument.model_validate(record).cards)
                else:
                    cards.append(ParsedCard.model_validate(record))
            except json.JSONDecodeError:
                raise UnreadableParsedCards(relative, number, "not JSON") from None
            except ValidationError as error:
                fields = sorted({".".join(str(part) for part in issue["loc"]) for issue in error.errors()})
                raise UnreadableParsedCards(relative, number, f"invalid {', '.join(fields)}") from None
    return cards


# ------------------------------------------------------------------------------------------------
# What the service returns
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CardTotals:
    """The headline counts; see this module's docstring for what each one counts."""

    parsed_cards: int
    cards: int
    occurrences: int
    exact_unique: int
    clusters: int
    teams: int
    linked_abbreviated: int
    unlinked_abbreviated: int

    @property
    def duplicate_rate(self) -> float:
        """The share of card positions that repeat a card already counted."""
        return 1 - self.clusters / self.cards if self.cards else 0.0


@dataclass(frozen=True, slots=True)
class ClusterSummary:
    """One cluster's row: who read it, how often, and how to recognise it."""

    cluster_id: str
    short_cite: str | None
    tag: str | None
    """The label's tag; `None` when the label is a card with no tag."""
    distinct_teams: int
    occurrences: int
    files: int
    teams: tuple[tuple[str, str], ...] | None
    """(school, team code) pairs, sorted; `None` unless teams were asked for."""


@dataclass(frozen=True, slots=True)
class CaselistCardReport:
    """The occurrence table and the statistics built from it, for one caselist."""

    caselist: str
    snapshot: date | None
    fingerprint_version: str
    totals: CardTotals
    top_clusters: tuple[ClusterSummary, ...]
    occurrences: tuple[CardOccurrence, ...]
    """Every occurrence, ordered by cluster, source and element. Carries team codes and cutter
    marks, so it is never printed. The parsed store (`v1-e31-t06`) does not persist it either: it
    writes one row per card per disclosure, keyed by the disclosure's digest, from :meth:`place`."""


# ------------------------------------------------------------------------------------------------
# The service
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CardPlacement:
    """One card with its fingerprint and the cluster it was placed in.

    What :meth:`CaselistCardStatsService.place` returns, and what the parse pipeline
    (`v1-e31-t06`) writes its occurrence table from.
    """

    card: ParsedCard
    fingerprint: str
    cluster_id: str
    membership: ClusterMembership


@dataclass(frozen=True, slots=True)
class ClusterPlacement:
    """A card's fingerprint and the cluster it was placed in, without the card (`v1-e40-t36`).

    What :class:`CardPlacer` gives for each card, in the order it was given them: what the parse
    pipeline writes its occurrence rows from, so that it never holds a caselist's cards at once.
    """

    fingerprint: str
    cluster_id: str
    membership: ClusterMembership


class CaselistCardStatsService:
    """Builds the occurrence table for one caselist and summarises it."""

    def __init__(
        self,
        caselists: CaselistRepository,
        thresholds: NearDuplicateThresholds | None = None,
        *,
        ellipsis_markers: Sequence[str] | None = None,
    ) -> None:
        self._caselists = caselists
        self._thresholds = thresholds or NearDuplicateThresholds()
        self._markers = tuple(ellipsis_markers) if ellipsis_markers is not None else None

    async def report(
        self,
        cards: Iterable[ParsedCard],
        *,
        caselist: str,
        snapshot: date | None = None,
        top: int = 10,
        include_teams: bool = False,
    ) -> CaselistCardReport:
        """The occurrence table and statistics for `caselist`, as of `snapshot` when one is given.

        `snapshot` leaves out parsed cards and disclosures from later snapshots, so the report is
        the one that could have been made on that date.
        """
        chosen = sorted(
            (
                card
                for card in cards
                if card.provenance.caselist == caselist
                and (snapshot is None or card.provenance.snapshot <= snapshot)
            ),
            key=_card_order,
        )
        placed = self.place(chosen)
        disclosures = await self._disclosures(caselist, snapshot)
        occurrences = _occurrences(placed, disclosures)
        return CaselistCardReport(
            caselist=caselist,
            snapshot=snapshot,
            fingerprint_version=FINGERPRINT_VERSION,
            totals=_totals(chosen, placed, occurrences),
            top_clusters=_top_clusters(placed, occurrences, top=top, include_teams=include_teams),
            occurrences=occurrences,
        )

    def place(self, cards: Sequence[ParsedCard]) -> list[CardPlacement]:
        """Fingerprint `cards`, cluster the full ones and link the abbreviated ones, in input order.

        Steps 1 to 3 of this module's docstring, without the join to disclosures: one placement per
        card, each in exactly one cluster. Cluster ids do not depend on the order of `cards`, and a
        full card's cluster does not depend on which abbreviated cards are present.
        """
        placer = self.placer()
        for card in cards:
            placer.add(card)
        return [
            CardPlacement(card, placed.fingerprint, placed.cluster_id, placed.membership)
            for card, placed in zip(cards, placer.placements(), strict=True)
        ]

    def placer(self) -> CardPlacer:
        """A :class:`CardPlacer` with this service's thresholds and markers, given no card yet."""
        return CardPlacer(self._thresholds, self._markers)

    async def _disclosures(self, caselist: str, snapshot: date | None) -> dict[str, list[Disclosure]]:
        by_source: defaultdict[str, list[Disclosure]] = defaultdict(list)
        cursor: str | None = None
        while True:
            page = await self._caselists.list_disclosures(
                caselist=caselist, limit=_DISCLOSURE_PAGE, cursor=cursor
            )
            for disclosure in page.items:
                if snapshot is None or disclosure.snapshot <= snapshot:
                    by_source[disclosure.source_sha256].append(disclosure)
            if page.next_cursor is None:
                return dict(by_source)
            cursor = page.next_cursor


class CardPlacer:
    """:meth:`CaselistCardStatsService.place`, given the cards one at a time (`v1-e40-t36`).

    No card can be placed before every card of the caselist has been seen, because a cluster spans
    sources, but placing them reads little of each card. :meth:`add` keeps, of every card, a
    :class:`~debate_core.application.ports.placement_state.PlacedCard`: its fingerprint, its range
    and completeness, the short-cite key a full card's copies are counted under, an abbreviated or
    cite-only card's link key (:func:`~debate_core.evidence.abbreviated_links.abbreviation_anchor`);
    and of the full cards, the words of the first body with each fingerprint, which the clusterer
    reads. Never a cite, a tag or a formatting span. So what it holds grows by a fingerprint per card
    and by the words of each distinct full body, and the parse pipeline (`v1-e31-t06`) can read a
    caselist's cards source by source and keep none of them.

    **Words are numbers in one vocabulary** (`v1-e40-t39`), :attr:`vocabulary`, and so are the words of
    the keys, numbered as cards come. The clusterer reads them as they are
    (:meth:`~debate_core.evidence.near_duplicates.BodyWords.from_numbers`): which number a word has
    decides nothing, only that one word has one number.

    **From the placement state** (`v1-e31-t10`). What :meth:`add` keeps of a card is exactly what the
    rebuild's placement state keeps of it. A placer begun from a state (:meth:`adopt`) takes its cards
    by :meth:`add_placed`, with the stored words of each body and the stored MinHash signatures, and
    places every card as a placer given the same cards' documents would: each card is the same
    :class:`PlacedCard`, each body the same words, each signature the same function of them.
    It clusters only the bodies the state does not hold and the stored ones those can move
    (`v1-e31-t39`, :func:`~debate_core.evidence.placed_components.place_bodies`); every abbreviated or
    cite-only card is linked again, because any full card can give it a link or take it away, and
    linking them all took 1.2 of a rebuild's 247 seconds. :meth:`state` is the state the next run begins
    from.

    The linker compares an abbreviated card with a full card's body words. Those are taken from the
    first body with the full card's fingerprint, which is the SHA-256 of the body under the
    normalization :func:`~debate_core.evidence.near_duplicates.matching_words` reads words through,
    so every full card with one fingerprint has the same words. They are read from the clusterer's
    :class:`~debate_core.evidence.near_duplicates.BodyWords`, a number per word, rather than held
    as a tuple of strings per body: about 2 GB over the whole `hspolicy26` store before
    `v1-e40-t39`.
    """

    def __init__(self, thresholds: NearDuplicateThresholds, markers: tuple[str, ...] | None) -> None:
        self._thresholds = thresholds
        self._markers = markers
        self._fingerprints: list[str] = []
        self._known: dict[str, str] = {}
        """Each fingerprint seen, to itself: the cards that share one hold one string."""
        self._anchors: dict[int, AbbreviationAnchor | None] = {}
        """The link key of each card that is not full, by its position; `None` when it has none."""
        self._words: dict[str, array[int]] = {}
        """The words of each distinct full body, as numbers in :attr:`vocabulary`."""
        self._copies: Counter[tuple[str, str | None]] = Counter()
        self._numbers: dict[str, int] = {}
        self._spelled: list[str] = []
        self._signatures: dict[str, array[int]] = {}
        """MinHash signatures by fingerprint: those a placement state held, and every body signed by
        :meth:`placements`."""
        self._places: dict[str, BodyPlace] = {}
        """Where each body goes: those a placement state held, until :meth:`placements` places all."""

    @property
    def rules(self) -> str:
        """The digest a placement state made by this placer is stamped with (:func:`placement_rules`)."""
        return placement_rules(self._markers, self._thresholds)

    def adopt(self, state: PlacementState) -> None:
        """Begin from a placement state, before any card is given. Every card of every source the state
        holds is then given by :meth:`add_placed`, and the others by :meth:`add`."""
        if self._fingerprints or self._spelled:
            raise ValueError("a placer adopts a state before it is given any card")
        self._spelled = list(state.vocabulary)
        self._numbers = {word: number for number, word in enumerate(self._spelled)}
        self._signatures = {
            fingerprint: body.signature
            for fingerprint, body in state.bodies.items()
            if body.signature is not None
        }
        self._places = {
            fingerprint: BodyPlace(body.cluster, body.component, body.shingles)
            for fingerprint, body in state.bodies.items()
        }

    def state(
        self,
        sources: Mapping[str, tuple[PlacedCard, ...]],
        *,
        parser_version: str,
        profile_version: str,
        fingerprint_version: str,
        month: str,
    ) -> PlacementState:
        """The placement state of the cards placed, `sources` being what :meth:`add` and
        :meth:`add_placed` took of each. After :meth:`placements`.

        Its words are numbered in sorted order, not in the order this placer met them, so the state is
        the same whichever sources came from a document and whichever from an earlier state.
        """
        order = sorted(range(len(self._spelled)), key=self._spelled.__getitem__)
        sorted_number = [0] * len(order)
        for number, met in enumerate(order):
            sorted_number[met] = number
        renumbered = sorted_number.__getitem__

        def key(numbers: tuple[int, ...]) -> tuple[int, ...]:
            return tuple(map(renumbered, numbers))

        def card(placed: PlacedCard) -> PlacedCard:
            anchor = placed.anchor
            return replace(
                placed,
                short_cite_key=None if placed.short_cite_key is None else key(placed.short_cite_key),
                anchor=None
                if anchor is None
                else replace(
                    anchor,
                    short_cite_key=key(anchor.short_cite_key),
                    opening_words=key(anchor.opening_words),
                    closing_words=key(anchor.closing_words),
                ),
            )

        return PlacementState(
            parser_version=parser_version,
            profile_version=profile_version,
            fingerprint_version=fingerprint_version,
            rules=self.rules,
            month=month,
            vocabulary=tuple(map(self._spelled.__getitem__, order)),
            sources={sha256: tuple(map(card, cards)) for sha256, cards in sources.items()},
            bodies={
                fingerprint: PlacedBody(
                    words=array("I", map(renumbered, words)),
                    signature=self._signatures.get(fingerprint),
                    cluster=self._places[fingerprint].cluster,
                    component=self._places[fingerprint].component,
                    shingles=self._places[fingerprint].shingles,
                )
                for fingerprint, words in self._words.items()
            },
        )

    def add(self, card: ParsedCard) -> PlacedCard:
        """Take the next card, keeping only what placing it reads; what was kept."""
        fingerprint = card_fingerprint(card).exact_fingerprint
        if card.completeness is CardCompleteness.FULL:
            known = fingerprint in self._words
            key = short_cite_key(card.short_cite)
            placed = PlacedCard(
                first_element=card.provenance.first_element_index,
                last_element=card.provenance.last_element_index,
                completeness=card.completeness,
                fingerprint=fingerprint,
                short_cite_key=None if key is None else self._number(key.split(" ")),
                anchor=None,
            )
            self.add_placed(
                placed, None if known else array("I", self._number(matching_words(card.evidence_text)))
            )
            return placed
        anchor = abbreviation_anchor(card, self._markers)
        placed = PlacedCard(
            first_element=card.provenance.first_element_index,
            last_element=card.provenance.last_element_index,
            completeness=card.completeness,
            fingerprint=fingerprint,
            short_cite_key=None,
            anchor=None
            if anchor is None
            else PlacedAnchor(
                short_cite_key=self._number(anchor.short_cite_key.split(" ")),
                opening_words=self._number(anchor.opening_words),
                closing_words=self._number(anchor.closing_words),
                from_cite_line=anchor.from_cite_line,
            ),
        )
        self.add_placed(placed, None)
        return placed

    def add_placed(self, card: PlacedCard, words: array[int] | None) -> None:
        """Take the next card as :meth:`add` kept it. `words` are its body's words, as numbers in
        :attr:`vocabulary`, for a full card whose fingerprint this placer has not seen."""
        fingerprint = self._known.setdefault(card.fingerprint, card.fingerprint)
        if card.completeness is CardCompleteness.FULL:
            if fingerprint not in self._words:
                if words is None:
                    raise ValueError("a full card's body is given with the first card of its fingerprint")
                self._words[fingerprint] = words
            key = None if card.short_cite_key is None else " ".join(self._spell(card.short_cite_key))
            self._copies[(fingerprint, key)] += 1
        else:
            anchor = card.anchor
            self._anchors[len(self._fingerprints)] = (
                None
                if anchor is None
                else AbbreviationAnchor(
                    short_cite_key=" ".join(self._spell(anchor.short_cite_key)),
                    opening_words=self._spell(anchor.opening_words),
                    closing_words=self._spell(anchor.closing_words),
                    from_cite_line=anchor.from_cite_line,
                )
            )
        self._fingerprints.append(fingerprint)

    def _number(self, words: Iterable[str]) -> tuple[int, ...]:
        numbered: list[int] = []
        for word in words:
            number = self._numbers.get(word)
            if number is None:
                number = self._numbers[word] = len(self._spelled)
                self._spelled.append(word)
            numbered.append(number)
        return tuple(numbered)

    def _spell(self, numbers: Iterable[int]) -> tuple[str, ...]:
        return tuple(map(self._spelled.__getitem__, numbers))

    def placements(self) -> list[ClusterPlacement]:
        """One placement per card given, in the order given: steps 1 to 3 of this module's docstring."""
        # One word list for the clusterer and the linker, held as numbers (`v1-e40-t39`).
        words = BodyWords.from_numbers(self._words, self._spelled)
        self._places = place_bodies(words, self._signatures, self._thresholds, stored=self._places)
        clusters = {fingerprint: place.cluster for fingerprint, place in self._places.items()}
        full_by_cite: defaultdict[str | None, dict[str, FullCardWords]] = defaultdict(dict)
        for (fingerprint, key), copies in self._copies.items():
            full_by_cite[key][fingerprint] = FullCardWords(
                clusters[fingerprint], key, words.spelled(fingerprint), copies
            )

        # An abbreviated card links to a full card's cluster, or failing that is grouped with the
        # other abbreviated cards that matched no full card, or failing that is its own cluster.
        linked: dict[int, str] = {}
        keys: defaultdict[str, set[AbbreviationAnchor]] = defaultdict(set)
        not_grouped: set[str] = set()
        for position, anchor in self._anchors.items():
            if anchor is None:
                continue
            fingerprint = self._fingerprints[position]
            matches = matching_full_cards(anchor, full_by_cite[anchor.short_cite_key].values())
            cluster = link_abbreviated(anchor, matches)
            if cluster is not None:
                linked[position] = cluster
                continue
            keys[fingerprint].add(anchor)
            if matches:
                not_grouped.add(fingerprint)  # it matched full cards, of two different cards
        groups = group_unmatched_abbreviations(
            {
                fingerprint: next(iter(anchors))
                for fingerprint, anchors in keys.items()
                # One text under two short cites could join two authors' groups: it joins neither.
                if len(anchors) == 1 and fingerprint not in not_grouped
            }
        )

        placed: list[ClusterPlacement] = []
        for position, fingerprint in enumerate(self._fingerprints):
            if position not in self._anchors:
                placed.append(
                    ClusterPlacement(fingerprint, clusters[fingerprint], ClusterMembership.NEAR_DUPLICATE)
                )
            elif position in linked:
                placed.append(
                    ClusterPlacement(fingerprint, linked[position], ClusterMembership.ABBREVIATED_LINK)
                )
            elif fingerprint in groups:
                # Every unlinked card with this text goes with it, so identical text never splits.
                placed.append(
                    ClusterPlacement(fingerprint, groups[fingerprint], ClusterMembership.ABBREVIATED_LINK)
                )
            else:
                placed.append(ClusterPlacement(fingerprint, fingerprint, ClusterMembership.UNLINKED))
        return placed


def placement_rules(markers: tuple[str, ...] | None, thresholds: NearDuplicateThresholds) -> str:
    """The digest a placement state is stamped with beside the fingerprint version (`v1-e31-t10`).

    Of what decides what the state holds of a card: the ellipsis markers an abbreviated card's link
    key is read at and the fewest anchor words it needs; and of a body: the MinHash permutations and
    seed its signature is taken under, and, since the state holds its cluster (`v1-e31-t39`), both
    thresholds and every limit the clusterer has. How the clusterer applies them is the fingerprint
    version's to name, which `test_clusters_are_pinned_to_the_fingerprint_version.py` holds it to.
    """
    described = json.dumps(
        {
            "ellipsis_markers": list(markers if markers is not None else default_ellipsis_markers()),
            "min_anchor_words": MIN_ANCHOR_WORDS,
            "shingle_size": SHINGLE_SIZE,
            "minhash_permutations": MINHASH_PERMUTATIONS,
            "minhash_seed": MINHASH_SEED,
            "lsh_bands": LSH_BANDS,
            "lsh_rows_per_band": LSH_ROWS_PER_BAND,
            "jaccard": thresholds.jaccard,
            "containment": thresholds.containment,
            "short_body_shingles": SHORT_BODY_SHINGLES,
            "min_cut_share": MIN_CUT_SHARE,
            "min_overlap_share": MIN_OVERLAP_SHARE,
            "max_container_clusters": MAX_CONTAINER_CLUSTERS,
        },
        sort_keys=True,
    )
    return hashlib.sha256(described.encode("utf-8")).hexdigest()


def _card_order(card: ParsedCard) -> tuple[str, int, date, str]:
    provenance = card.provenance
    return (
        provenance.source_sha256,
        provenance.first_element_index,
        provenance.snapshot,
        provenance.source_path,
    )


def _occurrences(
    placed: Sequence[CardPlacement], disclosures: dict[str, list[Disclosure]]
) -> tuple[CardOccurrence, ...]:
    """One occurrence per occurrence key; later sightings only widen its snapshot range."""
    table: dict[OccurrenceKey, CardOccurrence] = {}
    for item in placed:
        provenance = item.card.provenance
        common = {
            "cluster_id": item.cluster_id,
            "exact_fingerprint": item.fingerprint,
            "fingerprint_version": FINGERPRINT_VERSION,
            "completeness": item.card.completeness,
            "membership": item.membership,
            "source_sha256": provenance.source_sha256,
            "element_index": provenance.first_element_index,
            "cutter_mark": extract_cutter_mark(item.card.full_cite),
            "tag": item.card.tag,
            "short_cite": item.card.short_cite,
        }
        sightings = [
            CardOccurrence.model_validate(
                {
                    **common,
                    "caselist": disclosure.caselist,
                    "school": disclosure.school,
                    "team_code": disclosure.team_code,
                    "side": disclosure.side,
                    "tournament": disclosure.tournament,
                    "round_label": disclosure.round_label,
                    "first_seen_snapshot": disclosure.snapshot,
                    "last_seen_snapshot": disclosure.snapshot,
                }
            )
            for disclosure in disclosures.get(provenance.source_sha256, ())
        ] or [
            CardOccurrence.model_validate(
                {
                    **common,
                    "caselist": provenance.caselist,
                    "camp": provenance.camp,
                    "first_seen_snapshot": provenance.snapshot,
                    "last_seen_snapshot": provenance.snapshot,
                }
            )
        ]
        for sighting in sightings:
            key = sighting.occurrence_key
            known = table.get(key)
            if known is None:
                table[key] = sighting
                continue
            table[key] = known.model_copy(
                update={
                    "first_seen_snapshot": min(known.first_seen_snapshot, sighting.first_seen_snapshot),
                    "last_seen_snapshot": max(known.last_seen_snapshot, sighting.last_seen_snapshot),
                }
            )
    return tuple(
        sorted(table.values(), key=lambda occurrence: (occurrence.cluster_id, occurrence.occurrence_key))
    )


def _totals(
    chosen: Sequence[ParsedCard], placed: Sequence[CardPlacement], occurrences: Sequence[CardOccurrence]
) -> CardTotals:
    abbreviated = [item for item in placed if item.card.completeness is not CardCompleteness.FULL]
    positions = {
        (item.card.provenance.source_sha256, item.card.provenance.first_element_index) for item in placed
    }
    return CardTotals(
        parsed_cards=len(chosen),
        cards=len(positions),
        occurrences=len(occurrences),
        exact_unique=len({item.fingerprint for item in placed}),
        clusters=len({item.cluster_id for item in placed}),
        teams=len({occurrence.team for occurrence in occurrences if occurrence.team is not None}),
        linked_abbreviated=len(
            {_position(item) for item in abbreviated if item.membership is ClusterMembership.ABBREVIATED_LINK}
        ),
        unlinked_abbreviated=len(
            {_position(item) for item in abbreviated if item.membership is ClusterMembership.UNLINKED}
        ),
    )


def _position(item: CardPlacement) -> tuple[str, int]:
    return (item.card.provenance.source_sha256, item.card.provenance.first_element_index)


def _top_clusters(
    placed: Sequence[CardPlacement], occurrences: Sequence[CardOccurrence], *, top: int, include_teams: bool
) -> tuple[ClusterSummary, ...]:
    members: defaultdict[str, list[CardOccurrence]] = defaultdict(list)
    for occurrence in occurrences:
        members[occurrence.cluster_id].append(occurrence)
    # A full card's short cite and tag describe a cluster better than an abbreviated one's. No short
    # cite and no tag count as "", as they did before either was None, so ties go as they always
    # went: "no tag" before every tag (`v1-e31-t14`).
    labels: defaultdict[str, Counter[tuple[str, str]]] = defaultdict(Counter)
    for item in placed:
        if item.card.completeness is CardCompleteness.FULL or item.cluster_id == item.fingerprint:
            labels[item.cluster_id][(item.card.short_cite or "", item.card.tag or "")] += 1

    summaries: list[ClusterSummary] = []
    for cluster_id, rows in members.items():
        teams = sorted({(team[1], team[2]) for row in rows if (team := row.team) is not None})
        short_cite, tag = _most_common(labels[cluster_id])
        summaries.append(
            ClusterSummary(
                cluster_id=cluster_id,
                short_cite=short_cite or None,
                tag=tag or None,
                distinct_teams=len({row.team for row in rows if row.team is not None}),
                occurrences=len(rows),
                files=len({row.source_sha256 for row in rows}),
                teams=tuple(teams) if include_teams else None,
            )
        )
    summaries.sort(key=lambda summary: (-summary.distinct_teams, -summary.occurrences, summary.cluster_id))
    return tuple(summaries[:top])


def _most_common(counts: Counter[tuple[str, str]]) -> tuple[str, str]:
    """The most frequent (short cite, tag), ties broken by the smallest, so the choice is stable."""
    if not counts:
        return ("", "")
    return min(counts, key=lambda label: (-counts[label], label))
