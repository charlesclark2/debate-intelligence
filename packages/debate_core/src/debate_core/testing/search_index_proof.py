"""The proof that format 5 answers as format 4 does, on the same documents (`v1-e39-t35`).

The PM's ruling Q2 of 2026-12-21 keeps format 5 on one condition among others: no search result and no
card a student sees changes. The proposal showed it on dev's index of 2026-12-16, 798 searches, 81,944
cards and 678,171 occurrences, and the ruling keeps that proof as a repeatable check. This module is the
check, for `scripts/search_index_format_five_proof.py` on a real index and for the tests on synthetic
ones:

* :func:`documents_of_index` reads the documents back out of an index of format 1 to 4, the single
  file, as the build handed them to the writer, so the running writer can write the same documents as
  format 5.
* :func:`vocabulary_terms` and :func:`proof_expressions` make the searches: 200 terms the index's own
  vocabulary holds, spread over how many documents hold them, searched alone, two at a time, and as
  two-word phrases. Each is searched with no filter and with three filters at once:
  :data:`PROOF_FILTERS`. On dev's index that is 399 expressions, 798 searches.
* :func:`compare_readers` asks two readers the same questions through the reader's own interface and
  counts the answers that are the same, whole: every hit of the first window of each search with its
  snippet, rank order and representative, every row of its count, then every document's card and
  every occurrence of it.

It prints nothing and returns counts, so neither a term nor a card ever leaves it.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Final

from debate_core.application.ports.search_index import IndexedOccurrence, SearchDocument
from debate_core.application.ports.search_index_reader import (
    CountRequest,
    MatchRequest,
    SearchIndexReader,
)
from debate_core.domain.caselist import Event, Side
from debate_core.domain.evidence_search import RANKING_WEIGHTS, SearchFilters
from debate_core.domain.search_index import (
    OPENEV_ID_FORMAT_VERSION,
    decode_font_size_spans,
    decode_formatting_spans,
)

__all__ = [
    "PROOF_FILTERS",
    "PROOF_TERMS",
    "ProofCounts",
    "compare_readers",
    "documents_of_index",
    "proof_expressions",
    "synthetic_documents",
    "vocabulary_terms",
]

PROOF_TERMS: Final = 200
"""How many of the vocabulary's terms the searches are made from."""

_MINIMUM_DOCUMENTS: Final = 3
"""A term is picked only if at least this many documents hold it, so a search has rows to compare."""

PROOF_FILTERS: Final = (
    SearchFilters(),
    SearchFilters(event=Event.POLICY, side=Side.AFF, first_seen_on_or_after=date(2026, 10, 1)),
)
"""Each expression is searched with no filter, then with an event, a side and a first-seen date at once."""

_WINDOW: Final = 60
"""How many hits of each ranking are compared: three of the pages' twenty."""

_COUNT_BATCH: Final = 100_000

_OCCURRENCE_COLUMNS: Final = (
    "ordinal, caselist, source_sha256, disclosure, first_element_index, last_element_index, snapshot, "
    "last_snapshot, completeness, attributed, provenance, side, school, team_code, tournament, round, camp, "
    "camp_year, camp_event, camp_file_title"
)


@dataclass(slots=True)
class ProofCounts:
    """How many answers were the same, and how many differed, of each kind. Counts only."""

    searches_same: int = 0
    searches_differ: int = 0
    rows_compared: int = 0
    documents_same: int = 0
    documents_differ: int = 0
    occurrences_same: int = 0
    occurrences_differ: int = 0

    @property
    def all_same(self) -> bool:
        """Every answer the same, and at least one of each kind asked."""
        return (
            self.searches_differ == self.documents_differ == self.occurrences_differ == 0
            and min(self.searches_same, self.documents_same, self.occurrences_same) > 0
        )

    def as_dict(self) -> dict[str, int | bool]:
        return {
            "searches_same": self.searches_same,
            "searches_differ": self.searches_differ,
            "rows_compared": self.rows_compared,
            "documents_same": self.documents_same,
            "documents_differ": self.documents_differ,
            "occurrences_same": self.occurrences_same,
            "occurrences_differ": self.occurrences_differ,
            "all_same": self.all_same,
        }


def _open_read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro&immutable=1", uri=True)


def documents_of_index(path: Path) -> Iterator[SearchDocument]:
    """Every document of a format 1 to 4 index, in doc id order, as the build handed it to the writer.

    Each card's spans come back without the parser's rule id and match source, which no index stores
    and no writer reads. Read in two ordered scans, so the whole index is never in memory.
    """
    connection = _open_read_only(path)
    try:
        format_version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        openev = ", openev_id" if format_version >= OPENEV_ID_FORMAT_VERSION else ", NULL"
        occurrences = connection.execute(
            f"SELECT doc_id, {_OCCURRENCE_COLUMNS}{openev} FROM occurrences ORDER BY doc_id, ordinal"
        )
        pending: tuple[Any, ...] | None = next(occurrences, None)
        documents = _open_read_only(path)
        try:
            for row in documents.execute(
                "SELECT doc_id, caselist, cluster_id, event, camp, tag, cite, short_cite, read_aloud, text, "
                "completeness, formatting_spans, font_size_spans, sides, first_seen, last_seen, file_count, "
                "team_count FROM documents ORDER BY doc_id"
            ):
                held: list[IndexedOccurrence] = []
                while pending is not None and pending[0] == row[0]:
                    held.append(_indexed_occurrence(pending[1:]))
                    pending = next(occurrences, None)
                yield SearchDocument(
                    doc_id=row[0],
                    caselist=row[1],
                    cluster_id=row[2],
                    event=row[3],
                    camp=row[4],
                    tag=row[5],
                    cite=row[6],
                    short_cite=row[7],
                    read_aloud=row[8],
                    text=row[9],
                    completeness=row[10],
                    formatting_spans=decode_formatting_spans(row[11]),
                    font_size_spans=decode_font_size_spans(row[12]),
                    sides=tuple(json.loads(row[13])),
                    first_seen=row[14],
                    last_seen=row[15],
                    file_count=row[16],
                    team_count=row[17],
                    occurrences=tuple(held),
                )
        finally:
            documents.close()
    finally:
        connection.close()


def _indexed_occurrence(row: Sequence[Any]) -> IndexedOccurrence:
    (
        ordinal,
        caselist,
        source_sha256,
        disclosure,
        first_element_index,
        last_element_index,
        snapshot,
        last_snapshot,
        completeness,
        attributed,
        provenance,
        side,
        school,
        team_code,
        tournament,
        round_label,
        camp,
        camp_year,
        camp_event,
        camp_file_title,
        openev_id,
    ) = row
    return IndexedOccurrence(
        ordinal=ordinal,
        caselist=caselist,
        source_sha256=source_sha256,
        disclosure=disclosure,
        first_element_index=first_element_index,
        last_element_index=last_element_index,
        snapshot=snapshot,
        last_snapshot=last_snapshot,
        completeness=completeness,
        attributed=bool(attributed),
        provenance=bool(provenance),
        side=side,
        school=school,
        team_code=team_code,
        tournament=tournament,
        round=round_label,
        camp=camp,
        camp_year=camp_year,
        camp_event=camp_event,
        camp_file_title=camp_file_title,
        openev_id=openev_id,
    )


def vocabulary_terms(path: Path, *, terms: int = PROOF_TERMS) -> tuple[str, ...]:
    """`terms` of a format 1 to 4 index's words, spread over how many documents hold each."""
    connection = _open_read_only(path)
    try:
        connection.execute("CREATE VIRTUAL TABLE temp.vocabulary USING fts5vocab(main, search, row)")
        held = [
            term
            for (term,) in connection.execute(
                "SELECT term FROM temp.vocabulary WHERE doc >= ? AND term GLOB '[a-z]*' "
                "ORDER BY doc DESC, term",
                (_MINIMUM_DOCUMENTS,),
            )
        ]
    finally:
        connection.close()
    step = max(1, len(held) // terms)
    return tuple(held[::step][:terms])


def proof_expressions(terms: Sequence[str]) -> tuple[str, ...]:
    """Each term alone, the terms two at a time, and two-word phrases: 399 expressions from 200 terms."""
    alone = [f'"{term}"' for term in terms]
    pairs = [f'"{first}" "{second}"' for first, second in zip(terms[::2], terms[1::2], strict=False)]
    phrases = [f'"{first} {second}"' for first, second in zip(terms[1::2], terms[2::2], strict=False)]
    return (*alone, *pairs, *phrases)


def _never() -> bool:
    return False


def _counted(reader: SearchIndexReader, expression: str, filters: SearchFilters) -> list[object]:
    rows: list[object] = []
    after = 0
    while True:
        batch = reader.count(
            CountRequest(
                expression=expression, filters=filters, after=after, limit=_COUNT_BATCH, expired=_never
            )
        )
        rows.extend(batch.rows)
        if batch.exhausted or not batch.rows:
            return rows
        after = batch.rows[-1].doc_id


def compare_readers(
    before: SearchIndexReader,
    after: SearchIndexReader,
    expressions: Iterable[str],
    *,
    keys: Callable[[], Iterable[tuple[str, str, int]]],
) -> ProofCounts:
    """Ask `before` and `after` the same searches, and the card and occurrences of every document `keys`
    names as `(caselist, cluster id, doc id)`, and count the answers that are the same."""
    counts = ProofCounts()
    rank = RANKING_WEIGHTS.bm25()
    for expression in expressions:
        for filters in PROOF_FILTERS:
            request = MatchRequest(
                expression=expression, rank=rank, filters=filters, offset=0, limit=_WINDOW, expired=_never
            )
            hits = before.match(request).hits, after.match(request).hits
            counted = _counted(before, expression, filters), _counted(after, expression, filters)
            counts.rows_compared += len(hits[0]) + len(counted[0])
            if hits[0] == hits[1] and counted[0] == counted[1]:
                counts.searches_same += 1
            else:
                counts.searches_differ += 1
    for caselist, cluster_id, doc_id in keys():
        if before.document(caselist, cluster_id) == after.document(caselist, cluster_id):
            counts.documents_same += 1
        else:
            counts.documents_differ += 1
        held = before.occurrences(doc_id), after.occurrences(doc_id)
        same = sum(1 for one, other in zip(*held, strict=False) if one == other)
        counts.occurrences_same += same
        counts.occurrences_differ += max(len(held[0]), len(held[1])) - same
    return counts


_WORDS: Final = (
    "zephyr",
    "granite",
    "basalt",
    "quorum",
    "lattice",
    "meridian",
    "cobalt",
    "tundra",
    "harbor",
    "ember",
    "solstice",
    "vertex",
    "prism",
    "cascade",
    "orchard",
    "falcon",
    "summit",
    "glacier",
    "beacon",
    "mosaic",
    "lantern",
    "thicket",
    "canyon",
    "bramble",
    "delta",
    "copper",
    "willow",
    "aurora",
    "fjord",
    "ridge",
    "sable",
)
_SCHOOLS: Final = ("Maple Grove", "Riverbend", "Cedar Hollow", "Lakeshore")
_TEAMS: Final = ("QX", "ZT", "LM", "PR")
_STORES: Final = (("hsld26", "LD"), ("hspf26", "PF"), ("hspolicy26", "POLICY"), ("openev", "POLICY"))
_EMPHASES: Final = ("UNDERLINE", "EMPHASIS", "CITE", "UNDERTAG", "ANALYTIC", "HIGHLIGHT", "BOLD", "SHRUNK")


def synthetic_documents(count: int, *, seed: int = 35) -> tuple[SearchDocument, ...]:
    """`count` invented documents shaped like the store's: four stores, camp files among them, every
    emphasis, highlight colours, font sizes, sources shared between documents, occurrences past the
    provenance limit, and a few without a tag. Every word, name and digest is made up."""
    from random import Random

    from debate_core.domain.search_index import IndexedFontSizeSpan, IndexedFormattingSpan, read_aloud_text
    from debate_core.domain.style_profile import RunEmphasis

    chance = Random(seed)
    documents: list[SearchDocument] = []
    per_store = max(2, count // 10)
    sources = {
        caselist: [f"{place * 1000 + number:064x}"[::-1] for number in range(1, per_store + 1)]
        for place, (caselist, _) in enumerate(_STORES)
    }
    for doc_id in range(1, count + 1):
        caselist, event = _STORES[doc_id % len(_STORES)]
        camp = caselist == "openev"
        text = " ".join(chance.choice(_WORDS) for _ in range(chance.randint(8, 60)))
        spans: list[IndexedFormattingSpan] = []
        for _ in range(chance.randint(0, 6)):
            start = chance.randrange(0, len(text) - 1)
            end = chance.randint(start + 1, min(len(text), start + 40))
            emphasis = RunEmphasis(chance.choice(_EMPHASES))
            colour = chance.choice(("yellow", "cyan", "green")) if emphasis is RunEmphasis.HIGHLIGHT else None
            spans.append(IndexedFormattingSpan(emphasis, start, end, colour))
        sizes = tuple(
            IndexedFontSizeSpan(start, start + 5, chance.choice((16, 22, 24)))
            for start in sorted(chance.sample(range(0, max(1, len(text) - 5)), k=min(2, len(text) // 10)))
        )
        held: list[IndexedOccurrence] = []
        for ordinal in range(chance.choice((1, 1, 2, 3, 7))):
            source = chance.choice(sources[caselist])
            provenance = ordinal < 5
            number = sources[caselist].index(source) + 1
            school, team = _SCHOOLS[number % len(_SCHOOLS)], _TEAMS[number % len(_TEAMS)]
            held.append(
                IndexedOccurrence(
                    ordinal=ordinal,
                    caselist=caselist,
                    source_sha256=source,
                    disclosure=None if camp else f"{number:064x}",
                    first_element_index=ordinal * 3,
                    last_element_index=ordinal * 3 + 2,
                    snapshot="2026-policy" if camp else f"2026-{9 + number % 3:02d}-0{1 + number % 8}",
                    last_snapshot="2026-policy" if camp else "2026-12-09",
                    completeness=chance.choice(("FULL", "FULL", "PARTIAL")),
                    attributed=number % 5 != 0,
                    provenance=provenance,
                    side=("AFF", "NEG")[number % 2] if provenance and not camp else None,
                    school=school if provenance and not camp else None,
                    team_code=team if provenance and not camp else None,
                    tournament="Invented Invitational" if provenance and not camp else None,
                    round=f"Round {1 + number % 6}" if provenance and not camp else None,
                    camp="Cascade Institute" if provenance and camp else None,
                    camp_year=2026 if provenance and camp else None,
                    camp_event="POLICY" if provenance and camp else None,
                    camp_file_title=f"Invented File {number}" if provenance and camp else None,
                    openev_id=None,
                )
            )
        sides = tuple(sorted({one.side for one in held if one.side is not None}))
        documents.append(
            SearchDocument(
                doc_id=doc_id,
                caselist=caselist,
                cluster_id=f"{doc_id * 7919:064x}",
                event=event,
                camp="Cascade Institute" if camp else None,
                tag=None if doc_id % 11 == 0 else " ".join(chance.choice(_WORDS) for _ in range(4)),
                cite=f"Lindqvist {doc_id % 30}, Invented Quarterly {chance.choice(_WORDS)}",
                short_cite=None if doc_id % 13 == 0 else f"Lindqvist {doc_id % 30}",
                read_aloud=read_aloud_text(text, spans),
                text=text,
                completeness=held[0].completeness,
                formatting_spans=tuple(spans),
                font_size_spans=sizes,
                sides=sides,
                first_seen=None if camp else min(one.snapshot for one in held),
                last_seen=None if camp else max(one.last_snapshot for one in held),
                file_count=len({one.source_sha256 for one in held}),
                team_count=len({(one.school, one.team_code) for one in held if one.school is not None}),
                occurrences=tuple(held),
            )
        )
    return tuple(documents)
