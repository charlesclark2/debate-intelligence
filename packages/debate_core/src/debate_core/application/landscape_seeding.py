"""The reading half of taxonomy seeding: one topic's parsed sources and the teams that disclosed them.

`scripts/seed_landscape_taxonomy.py` (`v1-e32-t01-position-taxonomy`) counts a topic's headings with
:func:`~debate_core.arguments.landscape.seeding.seed_candidates`, which takes plain values. This
module builds them from this machine's stores:

* **the sources** are the parsed entries of one version directory of the caselist's parsed card
  store, the newest unless one is named;
* **a source is on the topic** when one of its live disclosures (the suppression list neither stops
  nor holds it, :func:`~debate_core.application.caselist.parse_sources.live_disclosures`) resolves to
  the topic in `topics.yaml`, and, when a `through` date is given, is dated on or before it: the store
  as it stood at that snapshot (the position classifier, `v1-e32-t02`). A disclosure resolves by its
  snapshot's range, or first by a tournament entry its filename's tournament matches
  (:meth:`~debate_core.domain.landscape.TopicMap.resolve_disclosure`, `v1-e32-t06`), and in a range that
  says so a late disclosure (its tournament spelling first seen, among the caselist's live disclosures,
  before the range began) is on the earlier topic (`v1-e32-t51`);
* **the snapshots on the topic only through a tournament entry** are listed with how many of their
  live disclosures the entry put on the topic and how many they hold in all, so that a report on one
  says it reads part of a week (the PM's ruling of 2026-11-05);
* **the files on the other topic** (`v1-e32-t67`) are left out. For an on-topic disclosure of a tournament
  entry with `earlier_topic_files_set_apart`, the file's tags and headings are read for both topics'
  `check_words`: one holding only the earlier topic's is no source here and has no disclosure, so it is in
  no position, team count or trend. The reading counts them, with the files holding both or neither;
* **the caselist's names** are every school a disclosure's path names, with its team codes, whatever
  the date, so that seeding can take another school's name out of a heading;
* **its teams** come from those disclosures' paths, read by the importer's own path parser: the
  school and team code directories, and the side in the filename. A path with no readable school or
  team code is a disclosure by no known team. Teams are never read from the store, which holds no
  path, and never from heading text.
* **its disclosures**, for the landscape report (`v1-e32-t03`), are those same on-topic live
  disclosures as E30 records one (school, team code, side, tournament, round and snapshot), read by
  the same parser and held only in memory.

:func:`read_topic_disclosures` reads those same disclosures without the cards (`v1-e32-t72`): what the
copy of a finished report to prod scans it against, over the bucket's manifests.

Names stay in memory. A team's school and code, and the tournament the file was disclosed at, go to
the seeding function only to be taken out of that file's headings (a pocket named for a tournament
is not a position); nothing here writes, logs or returns them in a `repr`.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Awaitable, Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date

from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.parse_sources import (
    Disclosed,
    EnumeratedSource,
    enumerate_sources,
    live_disclosures,
)
from debate_core.application.caselist.path_parser import (
    UNKNOWN_SCHOOL,
    UNKNOWN_TEAM_CODE,
    parse_disclosure_path,
)
from debate_core.application.caselist.suppression import load_suppression_state
from debate_core.application.errors import DomainError
from debate_core.application.landscape_late_disclosures import TopicWords, WordClass, tags_and_headings
from debate_core.application.ports.parsed_store import DocumentRecord, ParsedStore, SourceOutcome
from debate_core.application.ports.suppression import SuppressionList, SuppressionState
from debate_core.arguments.landscape.seeding import SeedCard, SeedSource, SeedTeam
from debate_core.domain.caselist import Disclosure
from debate_core.domain.landscape import (
    OtherTopicFiles,
    Topic,
    TopicMap,
    TournamentEntrySnapshot,
    first_seen_spellings,
)

__all__ = ["SeedReading", "SeedingCannotStart", "read_seed_sources", "read_topic_disclosures"]


class SeedingCannotStart(DomainError):
    """The topic does not cover the caselist, or the caselist has no parsed version to read."""


@dataclass(frozen=True, slots=True)
class SeedReading:
    """What was read for one topic: the version directory, its counts, and the sources on the topic."""

    caselist: str
    version: str
    topic_id: str
    entries: int
    """Source entries in the version directory, whatever became of them."""
    parsed: int
    """Of those, the ones parsed into a document."""
    parsed_off_topic: int
    """Parsed sources not read as the topic's: no live disclosure on it, or a file set apart."""
    sources: tuple[SeedSource, ...] = field(repr=False)
    """The parsed sources on the topic, in digest order."""
    caselist_names: dict[str, tuple[str, ...]] = field(
        default_factory=lambda: dict[str, tuple[str, ...]](), repr=False
    )
    """Every school a disclosure of the caselist names, with its team codes, for seeding to strip."""
    newest_disclosure: date | None = None
    """The latest date among the on-topic disclosures read; None when no source was read."""
    disclosures: tuple[Disclosure, ...] = field(default=(), repr=False)
    """Every on-topic live disclosure of the sources read, as E30 records one, for the landscape report."""
    tournament_entry_snapshots: tuple[TournamentEntrySnapshot, ...] = ()
    """The snapshots on the topic only through a tournament entry, with their counts, in date order."""
    other_topic_files: OtherTopicFiles | None = None
    """The files the topic's entries set apart, counted; None when no entry sets files apart by `through`."""


@dataclass(frozen=True, slots=True)
class _TopicRule:
    """Which live disclosures of a caselist are on one topic, and which of their files are set apart.

    One rule for :func:`read_seed_sources` and :func:`read_topic_disclosures`, so that a report and the
    scan of its copy read the same disclosures.
    """

    topics: TopicMap
    topic: Topic
    caselist: str
    through: date | None
    state: SuppressionState = field(repr=False)
    first_seen: Mapping[str, date] = field(repr=False)
    earlier: Topic | None
    """The earlier topic whose files the topic's entries set apart; None when none does by `through`."""
    words: TopicWords | None = field(repr=False)

    @classmethod
    def of(
        cls,
        sources: Collection[EnumeratedSource],
        *,
        topics: TopicMap,
        topic: Topic,
        caselist: str,
        through: date | None,
        state: SuppressionState,
    ) -> _TopicRule:
        earlier = topics.sets_files_apart(topic.id, caselist, through)
        return cls(
            topics=topics,
            topic=topic,
            caselist=caselist,
            through=through,
            state=state,
            first_seen=first_seen_spellings(
                (
                    disclosure.provenance_date,
                    parse_disclosure_path(disclosure.path, event=topic.event).tournament,
                )
                for source in sources
                for disclosure in live_disclosures(source, state)
            ),
            earlier=earlier,
            words=TopicWords(topic=topic.check_words, other=earlier.check_words)
            if earlier is not None
            else None,
        )

    def holds(self, disclosure: Disclosed) -> bool:
        """Whether the disclosure is on the topic, whatever its date."""
        tournament = parse_disclosure_path(disclosure.path, event=self.topic.event).tournament
        resolved = self.topics.resolve_disclosure(
            self.caselist, disclosure.provenance_date, tournament, first_seen=self.first_seen
        )
        return resolved is not None and resolved.topic_id == self.topic.id

    def live(self, source: EnumeratedSource) -> list[Disclosed]:
        """The live disclosures of `source` on the topic, dated on or before `through`."""
        return [
            disclosure
            for disclosure in live_disclosures(source, self.state)
            if (self.through is None or disclosure.provenance_date <= self.through) and self.holds(disclosure)
        ]

    def reads_words_of(self, on_topic: Iterable[Disclosed]) -> bool:
        """Whether a file so disclosed has its words read, as an entry that sets files apart asks."""
        return self.words is not None and any(
            self.topics.set_apart_from(
                self.topic.id,
                self.caselist,
                disclosure.provenance_date,
                parse_disclosure_path(disclosure.path, event=self.topic.event).tournament,
            )
            for disclosure in on_topic
        )


async def read_topic_disclosures(
    *,
    local: LocalEvidence,
    suppression: SuppressionList,
    topic: Topic,
    caselist: str,
    through: date,
    topic_map: TopicMap,
    parsed: Collection[str] | None,
    document: Callable[[str], Awaitable[DocumentRecord | None]],
) -> tuple[Disclosure, ...]:
    """:attr:`SeedReading.disclosures` as :func:`read_seed_sources` gives them, without reading the cards.

    `parsed` is the digests of the sources the report's parsed store holds a document of; None, when that
    store cannot be read, takes every source as parsed, so a scan can only find more. `document` reads one
    source's document, and is asked only for a file whose words decide its topic.
    """
    sources = await enumerate_sources(local, caselist)
    state = await load_suppression_state(suppression)
    rule = _TopicRule.of(
        sources, topics=topic_map, topic=topic, caselist=caselist, through=through, state=state
    )
    found: list[Disclosure] = []
    for source in sources:
        if parsed is not None and source.sha256 not in parsed:
            continue
        on_topic = rule.live(source)
        if rule.words is not None and rule.reads_words_of(on_topic):
            record = await document(source.sha256)
            if record is not None and rule.words.classify(tags_and_headings(record)) is WordClass.OTHER_ONLY:
                continue
        found.extend(_disclosure(caselist, source.sha256, one, topic) for one in on_topic)
    return tuple(found)


async def read_seed_sources(
    *,
    store: ParsedStore,
    local: LocalEvidence,
    suppression: SuppressionList,
    topic: Topic,
    caselist: str,
    version: str | None = None,
    through: date | None = None,
    topic_map: TopicMap | None = None,
) -> SeedReading:
    """`caselist`'s parsed sources on `topic`, each with its disclosing teams and its cards' headings.

    With `through`, only disclosures dated on or before it count, so a source first disclosed later is
    left out as off the topic. `topic_map` is the whole of `topics.yaml`, whose other topics' tournament
    entries can take a disclosure off this one; None reads `topic` alone.
    """
    if not any(one.caselist == caselist for one in (*topic.caselists, *topic.tournaments)):
        raise SeedingCannotStart(f"topics.yaml gives {topic.id} no range of {caselist}")
    topics = topic_map if topic_map is not None else TopicMap(topics=(topic,))
    try:
        mapped = topics.topic(topic.id)
    except KeyError:
        mapped = None
    if mapped != topic:
        raise SeedingCannotStart(f"the topic map's {topic.id} is not the topic being read")
    versions = await store.version_directories(caselist)
    if version is None:
        if not versions:
            raise SeedingCannotStart(f"the parsed store holds no version of {caselist}")
        version = versions[-1]
    elif version not in versions:
        raise SeedingCannotStart(f"the parsed store holds no version {version} of {caselist}")
    disclosed = {source.sha256: source for source in await enumerate_sources(local, caselist)}
    names: dict[str, set[str]] = {}
    for enumerated in disclosed.values():
        for disclosure in enumerated.disclosures:
            read = parse_disclosure_path(disclosure.path, event=topic.event)
            if read.school != UNKNOWN_SCHOOL:
                codes = names.setdefault(read.school, set())
                if read.team_code != UNKNOWN_TEAM_CODE:
                    codes.add(read.team_code)
    state = await load_suppression_state(suppression)
    rule = _TopicRule.of(
        disclosed.values(), topics=topics, topic=topic, caselist=caselist, through=through, state=state
    )
    word_classes: Counter[WordClass] = Counter()
    set_apart: set[str] = set()
    entries = await store.read_entries(caselist, version)
    parsed = [entry for entry in entries if entry.outcome is SourceOutcome.PARSED]
    sources: list[SeedSource] = []
    disclosures: list[Disclosure] = []
    newest: date | None = None
    for entry in parsed:
        enumerated = disclosed.get(entry.source_sha256)
        on_topic = rule.live(enumerated) if enumerated is not None else []
        if not on_topic:
            continue
        record = await store.read_document(caselist, version, entry.source_sha256)
        if record is None:
            continue
        if rule.words is not None and rule.reads_words_of(on_topic):
            word_class = rule.words.classify(tags_and_headings(record))
            word_classes[word_class] += 1
            if word_class is WordClass.OTHER_ONLY:
                set_apart.add(entry.source_sha256)
                continue
        teams = tuple(_team(disclosure.path, topic) for disclosure in on_topic)
        disclosures.extend(_disclosure(caselist, entry.source_sha256, one, topic) for one in on_topic)
        latest = max(disclosure.provenance_date for disclosure in on_topic)
        newest = latest if newest is None else max(newest, latest)
        sources.append(SeedSource(sha256=entry.source_sha256, teams=teams, cards=_cards(record)))
    return SeedReading(
        caselist=caselist,
        version=version,
        topic_id=topic.id,
        entries=len(entries),
        parsed=len(parsed),
        parsed_off_topic=len(parsed) - len(sources),
        sources=tuple(sources),
        caselist_names={school: tuple(sorted(codes)) for school, codes in sorted(names.items())},
        newest_disclosure=newest,
        disclosures=tuple(disclosures),
        tournament_entry_snapshots=_tournament_entry_snapshots(
            topics, topic, caselist, disclosed.values(), state, rule.holds, through, set_apart
        ),
        other_topic_files=OtherTopicFiles(
            other_topic=rule.earlier.name,
            files=word_classes.total(),
            set_apart=word_classes[WordClass.OTHER_ONLY],
            both_topics=word_classes[WordClass.BOTH],
            neither_topic=word_classes[WordClass.NEITHER],
        )
        if rule.earlier is not None
        else None,
    )


def _tournament_entry_snapshots(
    topics: TopicMap,
    topic: Topic,
    caselist: str,
    sources: Iterable[EnumeratedSource],
    state: SuppressionState,
    on_the_topic: Callable[[Disclosed], bool],
    through: date | None,
    set_apart: Collection[str],
) -> tuple[TournamentEntrySnapshot, ...]:
    """Each snapshot on `topic` only through its tournament entries, with its live disclosures counted.

    A file `set_apart` is the other topic's: its disclosures are in the week and not on the topic.
    """
    live = [
        (disclosure, source.sha256 in set_apart)
        for source in sources
        for disclosure in live_disclosures(source, state)
    ]
    found: list[TournamentEntrySnapshot] = []
    for day in sorted({disclosure.provenance_date for disclosure, _ in live}):
        if through is not None and day > through:
            continue
        resolved = topics.resolve(caselist, day)
        if resolved is None or resolved.topic_id != topic.id or not resolved.tournament_entries_only:
            continue
        week = [(disclosure, apart) for disclosure, apart in live if disclosure.provenance_date == day]
        found.append(
            TournamentEntrySnapshot(
                snapshot=day,
                tournaments=tuple(
                    entry.name for entry in topic.tournaments if entry.covers_snapshot(caselist, day)
                ),
                disclosures_on_topic=sum(
                    1 for disclosure, apart in week if not apart and on_the_topic(disclosure)
                ),
                disclosures=len(week),
                names_withheld=any(entry.sets_apart_in(caselist, day) for entry in topic.tournaments),
            )
        )
    return tuple(found)


def _team(path: str, topic: Topic) -> SeedTeam:
    read = parse_disclosure_path(path, event=topic.event)
    own = (read.school, read.team_code)
    names = tuple(name for name in own if name not in (UNKNOWN_SCHOOL, UNKNOWN_TEAM_CODE))
    names += (read.tournament,) if read.tournament else ()
    known = read.school != UNKNOWN_SCHOOL and read.team_code != UNKNOWN_TEAM_CODE
    identity = f"{read.school.casefold()}/{read.team_code.casefold()}" if known else ""
    return SeedTeam(identity=identity, side=read.side, names=names, tournament=read.tournament or None)


def _disclosure(caselist: str, sha256: str, disclosed: Disclosed, topic: Topic) -> Disclosure:
    read = parse_disclosure_path(disclosed.path, event=topic.event)
    return Disclosure(
        source_sha256=sha256,
        caselist=caselist,
        snapshot=disclosed.provenance_date,
        event=topic.event,
        school=read.school,
        team_code=read.team_code,
        side=read.side,
        tournament=read.tournament,
        round_label=read.round_label,
        source_path=disclosed.path,
        parse_warnings=read.warnings,
    )


def _cards(record: DocumentRecord) -> tuple[SeedCard, ...]:
    """Each stored card's tag, path, first paragraph and short cite, as stored (version 1 or 2)."""
    stored = record.document.get("cards")
    cards: list[SeedCard] = []
    for card in stored if isinstance(stored, list) else []:
        if not isinstance(card, dict):
            continue
        tag = card.get("tag")
        short_cite = card.get("short_cite")
        path = card.get("section_path")
        provenance = card.get("provenance")
        first = provenance.get("first_element_index") if isinstance(provenance, dict) else None
        cards.append(
            SeedCard(
                tag=tag if isinstance(tag, str) and tag else None,
                section_path=tuple(part for part in path if isinstance(part, str))
                if isinstance(path, list)
                else (),
                first_element_index=first if isinstance(first, int) and not isinstance(first, bool) else None,
                short_cite=short_cite if isinstance(short_cite, str) and short_cite else None,
            )
        )
    return tuple(cards)
