"""The golden corpus's source snapshots: copied out of a local store, recorded, and checked.

`v1-e09-t01-golden-card-fixtures`, under the PM's ruling of 2026-11-14 (Q2 B): the repository is
public, so **no source page or snapshot enters it**. Each case's `case.json` records what identifies
its snapshot instead (`snapshot`, :class:`SnapshotRecord`): the raw bytes' SHA-256 and size, the
normalized text's SHA-256 and the stored document's, the URL, the fetch date and the access status.
The snapshots themselves sit in a local folder outside the repository and outside every worktree,
one folder per case:

    <snapshot folder>/<case_id>/raw              the response body exactly as stored
    <snapshot folder>/<case_id>/normalized.json  the stored `debate-snapshot-text/1` document

`import_golden_card.py record` writes them from the store `debate-research fetch` filled, and
`import_golden_card.py check --snapshots` verifies them. This module is what both run on, and what
`label_golden_card.py` reads a snapshot through.

## Reading the store

A snapshot is read the way the platform reads one: its record through
:class:`~debate_core.integrations.local.SqliteArticleRepository` and its blobs through
:meth:`~debate_core.application.snapshot_service.SnapshotService.load`, which checks every hash
before it returns. The SQLite file is opened read-only, and as immutable when it has no `-wal`
file, so copying a snapshot out of the store neither migrates it nor writes anything into it.

## Verifying a copy

:func:`load_recorded_snapshot` reads one case's copy back and fails outright, by
:class:`SnapshotProblemCode`, when it is missing, when the raw bytes do not hash to the recorded
digest or are not the recorded size, when the document does not hash to the recorded digest or is
malformed, when its text does not hash to the recorded digest, or when its text is not what the
current normalizer makes of it: the recorded version must be the current one, and normalizing the
text again must give the same text (the normalizer is idempotent, `docs/evidence/normalization.md`).

## Reproducing a card's evidence

A case's evidence is its segments, `[start, end)` ranges of the snapshot's normalized text in
source order, as a card quotes them (`EvidenceSelection.of_offsets`). :func:`reproduces` says whether
they give the team card's evidence. Both sides are compared in one form (:func:`comparison_form`):

* the team card's body as the parser copied it, put through the evidence normalizer, then each of
  the format profile's omission markers (`…`, `...`, `[…]`, `[...]`, `***`) read as a word break;
* the snapshot's segments, each read as written, one after another (a card stores no joiner; its
  render shows an omission marker there);
* in both, each character put through the platform's matching normalization, the one exact card
  fingerprints use (`debate_core.evidence.fingerprints.normalize_for_matching`: NFKC, so a
  ligature is its letters; casefold; every quotation mark one `'` or `"`; every dash `-`;
  invisible characters removed), one character at a time, so each compared character still names
  the snapshot character it came from;
* and in both, three things that only lay text out are not compared: whitespace (a space, a
  paragraph break, or a space missing between words), the pilcrow `¶` that Verbatim's condense
  leaves where it ran a card's paragraphs together, and a hyphen that breaks a word at a line end
  (`eco- nomic`, a letter, a hyphen and a gap), which a PDF's text keeps and a cutter's copy may
  not, or the other way round.

The normalization policy keeps quote styles, dashes, case and line-end hyphens in quoted text and
leaves matching across them to the fingerprint normalizer (`docs/evidence/normalization.md`, "What
is deliberately not changed"); this is that matching, and it changes nothing that is stored. The
evidence a case holds is always the snapshot's own characters at its offsets. Every letter, digit
and other punctuation mark must be the same: a changed, added or dropped word, number or full stop
still fails.

## Breaks (`v1-e09-t24`, the PM's rulings of 2026-12-24)

A page can print a footnote marker the card does not hold, or holds in other characters. In the kritik
set only, a card that exact matching refuses is matched again through such **breaks**
(:func:`align_through_breaks`): each at most :data:`MAXIMUM_BREAK` compared characters on either side,
with no letters but the word "Footnote", so a dropped "not" is refused however short it is.
`expected.json` lists every accepted break by its place in the snapshot, and
:func:`reproduces_through_breaks` accepts those and no others. A case that lists none is held to exact
matching.

## The one hand-copied source (`v1-e09-t24`, Q1 A)

:data:`HAND_COPIED_LINKS` names the one article robots.txt disallows that a golden set may use, from the
coach's own copy (`fetch --paste`, `USER_SUPPLIED`), and only in the kritik set
(:func:`is_kritik_set`). Every other source, and every case of the main set, is retrieved from its
publisher.

Owned by `v1-e09-t01-golden-card-fixtures`.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import sqlite3
import subprocess
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Final

from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.domain import AccessStatus, ProvenanceMode, SpanPurpose, SpanStyle
from debate_core.evidence.fingerprints import normalize_for_matching
from debate_core.evidence.hashing import sha256_text
from debate_core.evidence.normalization import NORMALIZER_VERSION, normalize
from debate_core.evidence.snapshot_text import (
    MalformedSnapshotText,
    SnapshotText,
    SnapshotTextKeyMismatch,
    decode_snapshot_text,
    encode_snapshot_text,
)
from debate_core.integrations.local import (
    DATABASE_FILENAME,
    FsSnapshotStore,
    SqliteArticleRepository,
    SqliteDatabase,
)

__all__ = [
    "ACCESS_STATUSES_DROPPED",
    "APPROVED_GAPS_KEY",
    "DEFAULT_SNAPSHOT_FOLDER",
    "EXPECTED_FORMAT",
    "HAND_COPIED_LINKS",
    "KRITIK_SET_NAME",
    "MAXIMUM_BREAK",
    "NORMALIZED_NAME",
    "RAW_NAME",
    "WORD_BREAKS",
    "BreakAlignment",
    "BreakRefused",
    "ComparisonView",
    "FetchOutcome",
    "FetchReading",
    "SnapshotProblem",
    "SnapshotProblemCode",
    "SnapshotRecord",
    "StoreError",
    "TextBreak",
    "align_through_breaks",
    "case_structure_problems",
    "comparison_form",
    "comparison_view",
    "expected_structure_problems",
    "is_kritik_set",
    "load_from_store",
    "read_only_store",
    "snapshot_reader",
    "load_recorded_snapshot",
    "outside_every_checkout",
    "read_fetch_report",
    "reproduced_text",
    "reproduces",
    "reproduces_through_breaks",
    "team_comparison_text",
    "team_segments",
    "team_stretches",
    "write_snapshot_copy",
]

#: The PM's default for the local snapshot folder (2026-11-14): outside the repository and every
#: worktree, beside the operator's other local platform files.
DEFAULT_SNAPSHOT_FOLDER: Final = Path("~/.debate-intelligence/golden-snapshots")

RAW_NAME: Final = "raw"
NORMALIZED_NAME: Final = "normalized.json"

#: The format identifier of a case's `expected.json`.
EXPECTED_FORMAT: Final = "golden-card-expected/1"

#: Statuses that drop a case from the corpus: the source is no longer lawfully readable in full.
#: A metered, truncated or registration-walled page is PAYWALLED, never ACCESSIBLE (`AccessStatus`),
#: which covers a login-gated page and one cut short. ERROR (a transport or server failure) and
#: UNKNOWN (not fetched) drop nothing: the case is fetched again.
ACCESS_STATUSES_DROPPED: Final = frozenset(
    {
        AccessStatus.PAYWALLED,
        AccessStatus.BLOCKED,
        AccessStatus.ROBOTS_DISALLOWED,
        AccessStatus.NOT_FOUND,
        AccessStatus.UNSUPPORTED_TYPE,
    }
)

#: The kritik set's folder: its cases stand apart from the main golden set (v1-e09-t17, Q8 A).
KRITIK_SET_NAME: Final = "golden_cards_kritik"

#: The PM's written exception of 2026-12-24 (v1-e09-t24, Q1 A), for the kritik set only: the page a card
#: cites, and the manuscript's own link, which robots.txt disallows and the coach copied by hand.
HAND_COPIED_LINKS: Final[Mapping[str, str]] = {
    "https://eprints.lancs.ac.uk/id/eprint/143765/": (
        "https://eprints.lancs.ac.uk/id/eprint/143765/1/Algorithmic_Warfare_preprint.pdf"
    )
}


def is_kritik_set(fixtures_dir: Path) -> bool:
    return fixtures_dir.name == KRITIK_SET_NAME


_SHA256: Final = re.compile(r"[0-9a-f]{64}")
_ISO_DATE: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
_HTTP_URL: Final = re.compile(r"https?://\S+")
_CASE_ID: Final = re.compile(r"(policy|ld|pf)-\d{3}")


# --------------------------------------------------------------------------------------------
# Where the copies may live
# --------------------------------------------------------------------------------------------


def _checkouts(repository: Path) -> list[Path]:
    """The repository and every worktree of it, as `git worktree list` names them."""
    found = [repository.resolve()]
    try:
        listing = subprocess.run(
            ["git", "-C", str(repository), "worktree", "list", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return found
    found += [
        Path(line.removeprefix("worktree ")).resolve()
        for line in listing.splitlines()
        if line.startswith("worktree ")
    ]
    return found


def outside_every_checkout(folder: Path, repository: Path) -> bool:
    """Whether `folder` lies outside the repository and outside every worktree of it."""
    resolved = folder.expanduser().resolve()
    return not any(
        resolved == checkout or checkout in resolved.parents for checkout in _checkouts(repository)
    )


# --------------------------------------------------------------------------------------------
# What case.json records
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SnapshotRecord:
    """A case's snapshot, as `case.json` records it: digests, URL, date and status, never text."""

    url: str
    canonical_url: str
    final_url: str | None
    fetched_on: str
    access_status: str
    provenance_mode: str
    raw_sha256: str
    raw_byte_size: int
    normalized_text_sha256: str
    normalized_document_sha256: str
    normalizer_version: str
    extractor_version: str
    content_type: str | None
    paragraph_count: int

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> SnapshotRecord:
        return cls(**{name: data[name] for name in cls.__dataclass_fields__})

    @classmethod
    def of(cls, loaded: LoadedSnapshot, *, url: str, final_url: str | None) -> SnapshotRecord:
        snapshot = loaded.snapshot
        return cls(
            url=url,
            canonical_url=snapshot.canonical_url,
            final_url=final_url,
            fetched_on=snapshot.retrieved_at.date().isoformat(),
            access_status=snapshot.access_status.value,
            provenance_mode=snapshot.provenance_mode.value,
            raw_sha256=snapshot.sha256,
            raw_byte_size=len(loaded.raw_bytes),
            normalized_text_sha256=snapshot.normalized_text_hash,
            normalized_document_sha256=snapshot.normalized_blob_key,
            normalizer_version=snapshot.normalizer_version,
            extractor_version=snapshot.extractor_version,
            content_type=snapshot.content_type,
            paragraph_count=len(loaded.normalized.paragraphs),
        )


# --------------------------------------------------------------------------------------------
# The fetch reports `debate-research fetch --json` wrote
# --------------------------------------------------------------------------------------------


class FetchOutcome(StrEnum):
    """What one case's fetch report says to do with the case."""

    RECORD = "record"
    DROP = "drop"
    FETCH_AGAIN = "fetch again"
    NO_REPORT = "no fetch report"
    ANOTHER_LINK = "the report is for another link"
    NOT_RETRIEVED = "the snapshot was not retrieved from the publisher"
    NOT_HAND_COPIED = "the report is not the coach's pasted copy"


@dataclass(frozen=True)
class FetchReading:
    """One case's fetch report, read: the outcome and what recording needs. No page text."""

    outcome: FetchOutcome
    access_status: str | None = None
    snapshot_id: str | None = None
    final_url: str | None = None


def read_fetch_report(path: Path, source_link: str, *, hand_copied: bool = False) -> FetchReading:
    """Read the `--json` envelope `debate-research fetch` wrote for one case's source link.

    `hand_copied` is for the one source :data:`HAND_COPIED_LINKS` names, in the kritik set: its report is
    then the one `fetch --paste` wrote, USER_SUPPLIED with the status UNKNOWN, and nothing else records.

    An ACCESSIBLE report is under `data`, every other status's under `error.details`. A missing or
    unreadable file, or a report with no access status, is :attr:`FetchOutcome.NO_REPORT`.
    """
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return FetchReading(FetchOutcome.NO_REPORT)
    report: Any = None
    if isinstance(envelope, dict):
        report = envelope.get("data")
        if report is None and isinstance(envelope.get("error"), dict):
            report = envelope["error"].get("details")
    if not isinstance(report, dict) or report.get("access_status") not in AccessStatus.__members__:
        return FetchReading(FetchOutcome.NO_REPORT)
    status = AccessStatus(report["access_status"])
    if report.get("requested_url") != source_link:
        return FetchReading(FetchOutcome.ANOTHER_LINK, status.value)
    if status in ACCESS_STATUSES_DROPPED:
        return FetchReading(FetchOutcome.DROP, status.value)
    snapshot = report.get("snapshot")
    if hand_copied:
        pasted = report.get("provenance_mode") == ProvenanceMode.USER_SUPPLIED.value
        if not (pasted and status is AccessStatus.UNKNOWN and isinstance(snapshot, dict)):
            return FetchReading(FetchOutcome.NOT_HAND_COPIED, status.value)
        return FetchReading(FetchOutcome.RECORD, status.value, str(snapshot.get("snapshot_id")))
    if status is not AccessStatus.ACCESSIBLE or not isinstance(snapshot, dict):
        return FetchReading(FetchOutcome.FETCH_AGAIN, status.value)
    if report.get("provenance_mode") != ProvenanceMode.PUBLISHER_RETRIEVED.value:
        return FetchReading(FetchOutcome.NOT_RETRIEVED, status.value)
    return FetchReading(
        FetchOutcome.RECORD,
        status.value,
        snapshot_id=str(snapshot.get("snapshot_id")),
        final_url=report.get("final_url"),
    )


# --------------------------------------------------------------------------------------------
# Reading the store, read-only
# --------------------------------------------------------------------------------------------


class StoreError(RuntimeError):
    """The store holds no database, or not the snapshot a report names, or a damaged one."""


class _NoClock:
    """`SnapshotService.load` reads no clock; the port is required all the same."""

    def now(self) -> datetime:
        raise AssertionError("loading a snapshot never reads the clock")


class _NoIds:
    """`SnapshotService.load` mints no id; the port is required all the same."""

    def new_id(self) -> str:
        raise AssertionError("loading a snapshot never mints an id")


@contextmanager
def read_only_store(store_dir: Path) -> Iterator[SqliteDatabase]:
    """The database of the store at `store_dir`, open for reading: nothing in the store can change."""
    database_path = store_dir.expanduser() / DATABASE_FILENAME
    if not database_path.is_file():
        raise StoreError("the store has no database; is it the data folder `debate-research fetch` used?")
    # Read-only, and without the -wal and -shm files a read-only connection to a WAL database
    # otherwise leaves behind: with no -wal file, every committed write is in the database file
    # itself, so it can be read as immutable. A -wal file means a writer is open or ended without a
    # checkpoint; then the read goes through SQLite's locking, still read-only.
    wal = database_path.with_name(f"{database_path.name}-wal")
    flags = "mode=ro" if wal.exists() else "mode=ro&immutable=1"
    connection = sqlite3.connect(
        f"{database_path.resolve().as_uri()}?{flags}", uri=True, isolation_level=None
    )
    connection.row_factory = sqlite3.Row
    try:
        yield SqliteDatabase(connection, path=database_path)
    finally:
        connection.close()


def snapshot_reader(store_dir: Path) -> SnapshotService:
    """Loads snapshots of the store at `store_dir`, every hash checked; it can make none."""
    return SnapshotService(
        blobs=FsSnapshotStore(store_dir.expanduser()), clock=_NoClock(), id_generator=_NoIds()
    )


def load_from_store(store_dir: Path, snapshot_id: str) -> LoadedSnapshot:
    """The snapshot `snapshot_id` in the store at `store_dir`, every hash checked, read-only."""
    with read_only_store(store_dir) as database:
        service = snapshot_reader(store_dir)

        async def load() -> LoadedSnapshot:
            snapshot = await SqliteArticleRepository(database).get_snapshot(snapshot_id)
            return await service.load(snapshot)

        try:
            return asyncio.run(load())
        except Exception as error:  # noqa: BLE001 - every failure is one refusal, named by its type
            raise StoreError(f"snapshot {snapshot_id} cannot be loaded: {type(error).__name__}") from error


def _write_atomically(path: Path, data: bytes) -> None:
    temporary = path.with_name(f".{path.name}.partial")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def write_snapshot_copy(loaded: LoadedSnapshot, folder: Path) -> None:
    """Write one case's copy, `raw` and `normalized.json`, into `folder` (created if needed)."""
    document = encode_snapshot_text(loaded.normalized)
    if hashlib.sha256(document).hexdigest() != loaded.snapshot.normalized_blob_key:
        raise StoreError("the normalized document does not encode to the bytes the store holds")
    folder.mkdir(parents=True, exist_ok=True)
    _write_atomically(folder / RAW_NAME, loaded.raw_bytes)
    _write_atomically(folder / NORMALIZED_NAME, document)


# --------------------------------------------------------------------------------------------
# Verifying a copy
# --------------------------------------------------------------------------------------------


class SnapshotProblemCode(StrEnum):
    MISSING = "the snapshot copy is missing"
    RAW_DIGEST = "the raw bytes do not hash to the recorded SHA-256"
    RAW_SIZE = "the raw bytes are not the recorded size"
    DOCUMENT_DIGEST = "the normalized document does not hash to the recorded SHA-256"
    DOCUMENT_MALFORMED = "the normalized document is malformed"
    TEXT_DIGEST = "the normalized text does not hash to the recorded SHA-256"
    NORMALIZER = "the text is not what the current normalizer makes of it"


class SnapshotProblem(Exception):
    def __init__(self, code: SnapshotProblemCode) -> None:
        super().__init__(code.value)
        self.code = code


def load_recorded_snapshot(folder: Path, record: SnapshotRecord) -> SnapshotText:
    """Read one case's copy back, checked against `record`; raise :class:`SnapshotProblem`."""
    raw_path, document_path = folder / RAW_NAME, folder / NORMALIZED_NAME
    if not raw_path.is_file() or not document_path.is_file():
        raise SnapshotProblem(SnapshotProblemCode.MISSING)
    raw = raw_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record.raw_sha256:
        raise SnapshotProblem(SnapshotProblemCode.RAW_DIGEST)
    if len(raw) != record.raw_byte_size:
        raise SnapshotProblem(SnapshotProblemCode.RAW_SIZE)
    try:
        text = decode_snapshot_text(
            document_path.read_bytes(), expected_key=record.normalized_document_sha256
        )
    except SnapshotTextKeyMismatch as error:
        raise SnapshotProblem(SnapshotProblemCode.DOCUMENT_DIGEST) from error
    except MalformedSnapshotText as error:
        raise SnapshotProblem(SnapshotProblemCode.DOCUMENT_MALFORMED) from error
    if sha256_text(text.text) != record.normalized_text_sha256:
        raise SnapshotProblem(SnapshotProblemCode.TEXT_DIGEST)
    if (
        text.normalizer_version != NORMALIZER_VERSION
        or record.normalizer_version != NORMALIZER_VERSION
        or normalize(text.text, NORMALIZER_VERSION).text != text.text
    ):
        raise SnapshotProblem(SnapshotProblemCode.NORMALIZER)
    return text


# --------------------------------------------------------------------------------------------
# Reproducing the evidence
# --------------------------------------------------------------------------------------------

#: What separates words and is not compared: the only whitespace normalized text holds (rule 6 of
#: `evidence-normalizer-v1`), and the pilcrow Verbatim's condense leaves between paragraphs.
WORD_BREAKS: Final = frozenset(" \n\u00b6")
#: A hyphen that, after a letter and before a word break, breaks a word at a line end.
_LINE_END_HYPHENS: Final = frozenset("-\u2010")


@dataclass(frozen=True)
class ComparisonView:
    """Text in comparison form, the snapshot (or card) position of each of its characters, and
    where each of its words ends."""

    text: str
    positions: tuple[int, ...]
    word_ends: tuple[int, ...]


def comparison_view(text: str, offset: int = 0) -> ComparisonView:
    """`text` in comparison form (module docstring), each character's position in `text` plus
    `offset`, and the end of each word: a word ends where a word break or a line-end hyphen was."""
    characters: list[str] = []
    positions: list[int] = []
    word_ends: list[int] = []

    def end_word() -> None:
        if characters and (not word_ends or word_ends[-1] != len(characters)):
            word_ends.append(len(characters))

    for index, character in enumerate(text):
        if character in WORD_BREAKS:
            end_word()
            continue
        if (
            character in _LINE_END_HYPHENS
            and index > 0
            and text[index - 1].isalpha()
            and index + 1 < len(text)
            and text[index + 1] in WORD_BREAKS
        ):
            continue
        for folded in normalize_for_matching(character):
            characters.append(folded)
            positions.append(index + offset)
    end_word()
    return ComparisonView("".join(characters), tuple(positions), tuple(word_ends))


def comparison_form(text: str) -> str:
    """`text` as it is compared (module docstring); never stored, displayed or written back."""
    return comparison_view(text).text


def team_stretches(normalized: str, omission_markers: Iterable[str]) -> list[ComparisonView]:
    """The normalized card split at its omission markers, each stretch in comparison form."""
    markers = sorted({marker for marker in omission_markers if marker}, key=len, reverse=True)
    pattern = re.compile("|".join(re.escape(marker) for marker in markers)) if markers else None
    bounds: list[tuple[int, int]] = []
    start = 0
    for match in pattern.finditer(normalized) if pattern else ():
        bounds.append((start, match.start()))
        start = match.end()
    bounds.append((start, len(normalized)))
    views = [comparison_view(normalized[a:b], a) for a, b in bounds]
    return [view for view in views if view.text]


def team_segments(evidence_text: str, omission_markers: Iterable[str]) -> list[str]:
    """The team card's body, normalized, in comparison form, split at its omission markers."""
    normalized = normalize(evidence_text, NORMALIZER_VERSION).text
    return [view.text for view in team_stretches(normalized, omission_markers)]


def team_comparison_text(evidence_text: str, omission_markers: Iterable[str]) -> str:
    """The team card's body in comparison form, its omission markers left out."""
    return "".join(team_segments(evidence_text, omission_markers))


def reproduced_text(snapshot_text: str, segments: Sequence[Sequence[int]]) -> str:
    """The case's segments of the snapshot, in comparison form, one after another."""
    return "".join(comparison_form(snapshot_text[start:end]) for start, end in segments)


def reproduces(
    snapshot_text: str, segments: Sequence[Sequence[int]], evidence_text: str, omission_markers: Iterable[str]
) -> bool:
    """Whether the segments give the team card's evidence exactly, in comparison form."""
    return bool(segments) and reproduced_text(snapshot_text, segments) == team_comparison_text(
        evidence_text, omission_markers
    )


# --------------------------------------------------------------------------------------------
# Matching through small breaks (v1-e09-t24)
# --------------------------------------------------------------------------------------------

#: The most compared characters a break may have on either side (the PM's ruling Q2 A, 2026-12-24).
MAXIMUM_BREAK: Final = 12
#: The only letters a break may hold, on either side: what a publisher's page prints before a number.
_MARKER_WORD: Final = "footnote"
#: How many compared characters must agree for the two texts to count as together again.
_ANCHOR: Final = 16
#: How far past a difference the texts are looked for, so that a refusal can say how long a break is.
_BREAK_SEARCH: Final = 400


@dataclass(frozen=True)
class TextBreak:
    """One place where a card and its article differ: offsets and lengths only, safe to print.

    `card_offset` counts the compared characters of the card's stretch before it; `start` and `end` are
    the snapshot's own offsets. The two lengths are in compared characters.
    """

    card_offset: int
    card_characters: int
    start: int
    end: int
    article_characters: int
    holds_letters: bool

    @property
    def accepted(self) -> bool:
        return not self.holds_letters and max(self.card_characters, self.article_characters) <= MAXIMUM_BREAK

    def summary(self) -> str:
        return (
            f"{self.card_characters} characters of the card, {self.article_characters} of the article "
            f"at {self.start}-{self.end}, after {self.card_offset} of the card's"
        )

    def to_json(self) -> dict[str, int]:
        return {"start": self.start, "end": self.end, "card_characters": self.card_characters}


@dataclass(frozen=True)
class BreakAlignment:
    """One stretch of a card found in the article: each compared character's place, and its breaks."""

    to_page: tuple[int | None, ...]
    page_end: int
    breaks: tuple[TextBreak, ...]


class BreakRefused(Exception):
    """A stretch that is not in the article even through breaks; the message holds counts only."""


def _letters_allowed(*sides: str) -> bool:
    return all("".join(c for c in side if c.isalpha()) in ("", _MARKER_WORD) for side in sides)


def _together_again(card: str, article: str) -> tuple[int, int] | None:
    """The fewest characters to pass over in `card` and in `article` for the two to agree again."""
    for total in range(1, 2 * _BREAK_SEARCH):
        for in_card in range(max(0, total - _BREAK_SEARCH), min(total, len(card), _BREAK_SEARCH) + 1):
            rest = card[in_card : in_card + _ANCHOR]
            if article.startswith(rest, total - in_card) and (rest or total == in_card):
                return in_card, total - in_card
    return None


def _align_from(page: ComparisonView, stretch: ComparisonView, start: int) -> BreakAlignment:
    to_page: list[int | None] = [None] * len(stretch.text)
    breaks: list[TextBreak] = []
    at, found, since = 0, start, 0
    while at < len(stretch.text):
        if found < len(page.text) and stretch.text[at] == page.text[found]:
            to_page[at] = found
            at, found = at + 1, found + 1
            continue
        passed = _together_again(stretch.text[at:], page.text[found : found + _BREAK_SEARCH + _ANCHOR])
        if passed is None:
            raise BreakRefused(f"{at} of {len(stretch.text)} characters found")
        in_card, in_page = passed
        # The word after a marker can begin with the marker's own letters ("belief[Footnote 12] for"), so
        # the difference is seen a few characters late. Text passed over on one side only is the same text
        # passed over a little earlier; the earliest place that leaves an allowed break is its own.
        back = 0
        if (in_card == 0) != (in_page == 0):
            card_side = in_page == 0
            text, place, length = (stretch.text, at, in_card) if card_side else (page.text, found, in_page)
            while (
                not _letters_allowed(text[place - back : place - back + length])
                and at - back > since
                and text[place - back - 1] == text[place - back - 1 + length]
            ):
                back += 1
            if not _letters_allowed(text[place - back : place - back + length]):
                back = 0
        card_at, page_at = at - back, found - back
        for step in range(back):
            to_page[card_at + in_card + step] = page_at + in_page + step
        if in_card:
            to_page[card_at : card_at + in_card] = [None] * in_card
        card_side_text = stretch.text[card_at : card_at + in_card]
        page_side_text = page.text[page_at : page_at + in_page]
        first = page.positions[page_at] if page_at < len(page.positions) else page.positions[-1] + 1
        last = page.positions[page_at + in_page - 1] + 1 if in_page else first
        breaks.append(
            TextBreak(
                card_offset=card_at,
                card_characters=in_card,
                start=first,
                end=last,
                article_characters=in_page,
                holds_letters=not _letters_allowed(card_side_text, page_side_text),
            )
        )
        at, found = at + in_card, found + in_page
        since = card_at + in_card
    return BreakAlignment(tuple(to_page), found, tuple(breaks))


def align_through_breaks(page: ComparisonView, stretch: ComparisonView, cursor: int = 0) -> BreakAlignment:
    """`stretch` of a card in `page` from `cursor` on, with every break between them, accepted or not.

    It starts wherever the stretch's first characters stand, and the first start with only accepted
    breaks is taken, or else the one with the fewest that are not. Raises :class:`BreakRefused`.
    """
    opening = stretch.text[:_ANCHOR]
    best: BreakAlignment | None = None
    stopped: BreakRefused | None = None
    start = page.text.find(opening, cursor)
    while start >= 0:
        try:
            alignment = _align_from(page, stretch, start)
        except BreakRefused as refused:
            stopped = stopped or refused
        else:
            over = sum(not one.accepted for one in alignment.breaks)
            if best is None or over < sum(not one.accepted for one in best.breaks):
                best = alignment
            if over == 0:
                break
        start = page.text.find(opening, start + 1)
    if best is None:
        raise stopped or BreakRefused(f"0 of {len(stretch.text)} characters found")
    return best


def reproduces_through_breaks(
    snapshot_text: str,
    segments: Sequence[Sequence[int]],
    evidence_text: str,
    omission_markers: Iterable[str],
    listed: Sequence[Mapping[str, int]],
) -> bool:
    """Whether each segment gives its stretch of the card through exactly the breaks `listed`, all allowed."""
    stretches = team_stretches(normalize(evidence_text, NORMALIZER_VERSION).text, omission_markers)
    if not listed or len(stretches) != len(segments):
        return False
    found: list[TextBreak] = []
    for (start, end), stretch in zip(segments, stretches, strict=True):
        page = comparison_view(snapshot_text[start:end], start)
        try:
            alignment = align_through_breaks(page, stretch)
        except BreakRefused:
            return False
        if alignment.to_page[0] != 0 or alignment.page_end != len(page.text):
            return False
        found += alignment.breaks
    return all(one.accepted for one in found) and [one.to_json() for one in found] == list(listed)


# --------------------------------------------------------------------------------------------
# The structure CI checks: what a committed case must record, and nothing it may not
# --------------------------------------------------------------------------------------------

#: Where a case's selection came from, when that is not the coach's own cut. Only `tool-cut` is
#: known: the platform cut it and the coach kept it (the coach's ruling of 2026-12-22).
SELECTION_ORIGINS: Final = frozenset({"tool-cut"})

#: The gaps of the article's own text the coach approved, one by one (v1-e09-t69): each one's place, size
#: and date, never its text. Only a case with such a gap has the key.
APPROVED_GAPS_KEY: Final = "approved_gaps"

_CASE_KEYS: Final = frozenset(
    {
        "case_id",
        "candidate_id",
        "event",
        "season",
        "source_type",
        "length_band",
        "omission_cut",
        "coach_cut_and_reviewed_for_names",
        "selection_origin",
        "research_need",
        "source_link",
        "parser_version",
        "imported_on",
        "snapshot",
        APPROVED_GAPS_KEY,
    }
)
_APPROVAL_KEYS: Final = frozenset({"start", "characters", "approved_on"})


def _approval_problems(approvals: Any) -> list[str]:
    if not isinstance(approvals, list) or not approvals:
        return ["approved_gaps is not a non-empty list"]
    for one in approvals:
        if not (
            isinstance(one, dict)
            and set(one) == _APPROVAL_KEYS
            and _is_offset(one["start"])
            and _is_offset(one["characters"])
            and isinstance(one["approved_on"], str)
            and _ISO_DATE.fullmatch(one["approved_on"])
        ):
            return ["an approved gap is not {start, characters, approved_on}"]
    return []


def case_structure_problems(case: Mapping[str, Any], folder_name: str, *, kritik: bool = False) -> list[str]:
    """What a committed `case.json` lacks or holds that it may not. Empty when it is whole.

    `kritik` is for the kritik set, which may hold the coach's copy of :data:`HAND_COPIED_LINKS`' source.
    """
    problems: list[str] = []
    if case.get("case_id") != folder_name or not _CASE_ID.fullmatch(folder_name):
        problems.append("case_id is not the folder's name, or not <event>-<three digits>")
    if case.get("coach_cut_and_reviewed_for_names") is not True:
        problems.append("the coach's attestation is missing")
    extra = sorted(set(case) - _CASE_KEYS)
    if extra:
        problems.append(f"unexpected keys: {', '.join(extra)}")
    if "selection_origin" in case and case["selection_origin"] not in SELECTION_ORIGINS:
        problems.append("selection_origin is not a known origin")
    if APPROVED_GAPS_KEY in case:
        problems += _approval_problems(case[APPROVED_GAPS_KEY])
    snapshot = case.get("snapshot")
    if not isinstance(snapshot, dict):
        return [*problems, "no snapshot record"]
    missing = sorted(set(SnapshotRecord.__dataclass_fields__) - set(snapshot))
    if missing:
        return [*problems, f"snapshot record lacks: {', '.join(missing)}"]
    extra = sorted(set(snapshot) - set(SnapshotRecord.__dataclass_fields__))
    if extra:
        problems.append(f"snapshot record has unexpected keys: {', '.join(extra)}")
    for name in ("raw_sha256", "normalized_text_sha256", "normalized_document_sha256"):
        if not isinstance(snapshot[name], str) or not _SHA256.fullmatch(snapshot[name]):
            problems.append(f"snapshot {name} is not a SHA-256")
    for name in ("url", "canonical_url"):
        if not isinstance(snapshot[name], str) or not _HTTP_URL.fullmatch(snapshot[name]):
            problems.append(f"snapshot {name} is not an http(s) URL")
    if snapshot["url"] != case.get("source_link"):
        problems.append("snapshot url is not the case's source link")
    if not isinstance(snapshot["fetched_on"], str) or not _ISO_DATE.fullmatch(snapshot["fetched_on"]):
        problems.append("snapshot fetched_on is not a date")
    hand_copied = kritik and snapshot["url"] in HAND_COPIED_LINKS.values()
    status = AccessStatus.UNKNOWN if hand_copied else AccessStatus.ACCESSIBLE
    provenance = ProvenanceMode.USER_SUPPLIED if hand_copied else ProvenanceMode.PUBLISHER_RETRIEVED
    if snapshot["access_status"] != status.value:
        problems.append(f"snapshot access_status is not {status.value}")
    if snapshot["provenance_mode"] != provenance.value:
        problems.append(f"snapshot provenance_mode is not {provenance.value}")
    for name in ("raw_byte_size", "paragraph_count"):
        if type(snapshot[name]) is not int or snapshot[name] <= 0:
            problems.append(f"snapshot {name} is not a positive count")
    return problems


_EXPECTED_KEYS: Final = frozenset({"format", "case_id", "tag", "cite", "research_need", "segments", "spans"})
#: Only a case labelled through breaks lists any (v1-e09-t24).
_BREAKS_KEY: Final = "breaks"
_BREAK_KEYS: Final = frozenset({"start", "end", "card_characters"})
_SPAN_KEYS: Final = frozenset({"start", "end", "style", "purpose"})
#: Words that would name evidence text in `expected.json`, which holds offsets only.
_TEXT_KEYS: Final = frozenset({"text", "evidence", "evidence_text", "body", "quote", "quotation"})


def _is_offset(value: Any) -> bool:
    return type(value) is int and value >= 0


def _segment_problems(segments: Any) -> list[str]:
    if not isinstance(segments, list) or not segments:
        return ["segments is not a non-empty list"]
    previous_end = -1
    for segment in segments:
        if not (isinstance(segment, list) and len(segment) == 2 and all(_is_offset(v) for v in segment)):
            return ["a segment is not a [start, end] pair of offsets"]
        start, end = segment
        if start >= end:
            return ["a segment is empty or reversed"]
        if start <= previous_end:
            return ["segments are not in order, separated by omitted text"]
        previous_end = end
    return []


def _break_problems(breaks: Any, segments: list[list[int]]) -> list[str]:
    if not isinstance(breaks, list) or not breaks:
        return ["breaks is not a non-empty list"]
    for one in breaks:
        if not (isinstance(one, dict) and set(one) == _BREAK_KEYS and all(map(_is_offset, one.values()))):
            return ["a break is not {start, end, card_characters}"]
        if not any(a <= one["start"] <= one["end"] <= b for a, b in segments):
            return ["a break is not inside one segment"]
    return []


def _span_problems(spans: Any, segments: list[list[int]]) -> list[str]:
    if not isinstance(spans, list):
        return ["spans is not a list"]
    problems: list[str] = []
    by_style: dict[str, list[tuple[int, int]]] = {style.value: [] for style in SpanStyle}
    for span in spans:
        if not isinstance(span, dict) or set(span) != _SPAN_KEYS:
            return ["a span is not {start, end, style, purpose}"]
        start, end, style, purpose = span["start"], span["end"], span["style"], span["purpose"]
        if not (_is_offset(start) and _is_offset(end) and start < end):
            return ["a span's offsets are not a non-empty range"]
        if style not in by_style:
            return [f"a span's style is not one of {', '.join(sorted(by_style))}"]
        if purpose is not None and purpose not in {p.value for p in SpanPurpose}:
            return ["a span's purpose is not a SpanPurpose or null"]
        if not any(a <= start and end <= b for a, b in segments):
            problems.append("a span is not inside one segment")
        by_style[style].append((start, end))
    for style, ranges in by_style.items():
        ordered = sorted(ranges)
        if any(later[0] < earlier[1] for earlier, later in zip(ordered, ordered[1:], strict=False)):
            problems.append(f"{style} spans overlap")
    underlined = by_style[SpanStyle.UNDERLINE.value]
    for start, end in by_style[SpanStyle.HIGHLIGHT.value]:
        covered = sum(max(0, min(end, b) - max(start, a)) for a, b in underlined)
        if covered != end - start:
            problems.append("a highlight is not inside the underlining")
    return sorted(set(problems))


def _has_text_key(value: Any) -> bool:
    if isinstance(value, dict):
        return any(key in _TEXT_KEYS or _has_text_key(item) for key, item in value.items())
    if isinstance(value, list):
        return any(_has_text_key(item) for item in value)
    return False


def expected_structure_problems(
    expected: Mapping[str, Any], folder_name: str, *, kritik: bool = False
) -> list[str]:
    """What a committed `expected.json` lacks or holds that it may not. Empty when it is whole.

    It holds offsets into the recorded snapshot and the team's own tag, cite and research need,
    never evidence text (the spec's forbidden list): any key naming text is refused. `kritik` is for the
    kritik set, the only one whose labels run through a break and list it.
    """
    problems: list[str] = []
    if expected.get("format") != EXPECTED_FORMAT:
        problems.append(f"format is not {EXPECTED_FORMAT}")
    if expected.get("case_id") != folder_name:
        problems.append("case_id is not the folder's name")
    if set(expected) - {_BREAKS_KEY} != _EXPECTED_KEYS:
        problems.append(f"keys are not exactly {', '.join(sorted(_EXPECTED_KEYS))}")
    if _BREAKS_KEY in expected and not kritik:
        problems.append("breaks are the kritik set's only")
    if _has_text_key(dict(expected)):
        problems.append("a key names evidence text; expected.json holds offsets only")
    for name in ("tag", "research_need"):
        if not isinstance(expected.get(name), str) or not expected[name].strip():
            problems.append(f"{name} is not a non-empty string")
    if not isinstance(expected.get("cite"), dict):
        problems.append("cite is not an object")
    segment_problems = _segment_problems(expected.get("segments"))
    if segment_problems:
        return problems + segment_problems
    if _BREAKS_KEY in expected:
        problems += _break_problems(expected[_BREAKS_KEY], expected["segments"])
    return problems + _span_problems(expected.get("spans"), expected["segments"])
