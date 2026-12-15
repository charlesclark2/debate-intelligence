"""Moving evidence between the local store and the environment's bucket, and knowing what moved.

`debate-research store sync` is a thin command over this module (`v1-e29-t05-evidence-sync-cli`).
Everything that decides anything lives here: which objects differ, which of them may be written,
what is verified after a transfer, and what a re-run after an interruption is allowed to skip.

## Two keyspaces, because the local store is two directories

The bucket is one namespace. The local evidence directory is two, and they hold different kinds of
thing (`debate_core.integrations.local`):

::

    <data_dir>/objects/manifests/hsld26/2026-09-15.jsonl  <->  manifests/hsld26/2026-09-15.jsonl
    <data_dir>/blobs/sha256/ab/cd/abcd…def0               <->  raw/caselist/hsld26/sha256/ab/cd/abcd…def0

So a sync is not one key-for-key diff but one per :class:`SyncKeyspace`: a local store, a remote
store, and the prefix that the remote side adds to every key. Named objects add nothing and are
key-identical; content-addressed blobs are key-identical *after* the prefix that says which corpus
they belong to, which is why that prefix is an input to the run rather than a constant in here
(`docs/architecture/evidence-store-layout.md`).

## What the two kinds of object are allowed to do

| | named object | content-addressed blob |
|---|---|---|
| | `manifests/`, `reports/`, `files/` | `…/sha256/…` |
| Absent at the destination | `new`, transferred | `new`, transferred |
| Present, same content | `skipped` | `skipped` |
| Present, different content | `changed`, overwritten | **never**: `mismatched`, run fails |
| Only at the destination | `would_delete`, left alone | `would_delete`, left alone |

The second column is the evidence chain, not a safety margin. A key that is the SHA-256 of its own
bytes cannot legitimately hold different bytes, so a destination object of a different size under
that key means something already went wrong, and writing over it would destroy the evidence that it
did (:class:`~debate_core.application.ports.persistence.SnapshotStore`, architecture proposal §8).
A `changed` blob is therefore not a thing this module can produce.

`would_delete` is reported and never acted on. V1's sync does not delete, the everyday SSO profiles
cannot delete, and removing evidence is an operator procedure with its own credential
(`docs/runbooks/caselist-removal.md`, `v1-e30-t07`). Counting what a deleting sync *would* remove is
still worth doing: it is how an operator notices that the bucket holds a corpus their laptop does
not.

## Five things a sync never moves, either way

* **`manifests/_suppression/`** — the suppression list and the removal log. They are append-only
  and merged as a set union by `caselist remove` and `unsuppress`
  (`debate_core.application.caselist.suppression`); a sync that copied one side over the other
  would truncate whichever had more lines. A key at both ends is planned `skipped`, whatever
  either side holds, and so is a key only at the source. A key only at the destination is reported
  `would_delete` and, like every `would_delete`, left alone: it says the destination holds a list
  or log the source does not.
* **A blob whose digest is on the removal suppression list.** A takedown deleted it everywhere;
  a sync from a store that still held a copy must not put it back. Planned as `skipped`. The list
  is a required constructor argument, like every other path that can store a source (`v1-e30-t07`).
* **`parsed/`** — the parsed card store (`v1-e29-t12`). `caselist parse --publish` is its only
  publisher, and it reads the store from `<data_dir>/parsed/`, which is not a keyspace here. A pull
  used to copy the bucket's `parsed/` into `<data_dir>/objects/parsed/`, which no reader opens, and
  a push from a machine that had pulled could put an older per-source file, index, failures file or
  occurrence table over the one the publisher had sent since. Planned as `skipped`, whatever is on
  either side: a key only at the destination is skipped too, never `would_delete`, because the
  bucket's parsed store is not something this machine's `objects/` was meant to hold. A stale
  `objects/parsed/` copy is reported by :meth:`EvidenceSyncService.stale_parsed_copy`, for the
  operator to remove, and never deleted here.
* **`manifests/_run-state/`** — the run-state bundle (`v1-e40-t04`): this machine's manifests and
  database, which a bucket-mode run saves, the seed uploads and a removal rewrites and purges. Its
  rules are theirs (saved only when every snapshot it records is confirmed, never with a manifest
  the publisher withholds), and a sync that copied it would keep none of them. Skipped whatever is
  on either side, as `parsed/` is, never `would_delete`.
* **`reports/sync/`** — the weekly run's lock, `reports/sync/run-lock.json`, its state files under
  `reports/sync/state/` and the landscape's state under `reports/sync/landscape/` (`v1-e40-t27`). The
  lock changes only by compare-and-swap, and the bucket policy refuses a blind write of it
  (`v1-e40-t07`); the state files are written by the run as it goes, and the seed. A pull used to copy
  them into `<data_dir>/objects/reports/sync/`, which nothing reads (the data directory keeps its
  state files at its top), and a push from that machine sent the copies back: the lock blind, which the
  bucket refuses, stopping the push there, and the state files blind too, over the cloud run's. Skipped whatever is on either side, as `parsed/` is, never
  `would_delete`. `reports/sync-runs/` and `reports/sync-run-details/` are not under it and move as
  any report does.

A push also leaves out **a blob that only rows at a path a removal holds name** (`v1-e30-t22`): the
bytes a build from before `v1-e30-t13` imported at a removed file's path, which `caselist publish`
does not upload. Planned as `skipped`, from :data:`HeldBackDigests`, which the composition root
gives the service; a pull, which writes to this machine, is not affected.

And it leaves out **a manifest `caselist publish` withholds** (`v1-e30-t25`): one with a row the
list stops or at a path a removal holds, whose upload would publish the removed path, school and
team code again. The push asks the publisher, through :data:`WithheldManifests`, about each key
under `manifests/` it would otherwise send, `new` or `changed`, and plans it `skipped` with the
publisher's own message as the reason. The rule stays the publisher's, so it cannot drift from
what a publish does. A manifest the publisher cannot read, which a publish refuses whole, is
skipped with that refusal, which names the key and the line number. Asking costs no request: the
manifest is read from the local listing's entry, once per manifest the push would send, and one
already in the bucket, identical or journaled, is not asked about. A pull is not affected.

From `v1-e34-t29` until `v1-e29-t12` a sync moved `parsed/` and guarded only its occurrence
tables, refusing one stamped with a newer fingerprint version than this build's
(:mod:`debate_core.application.caselist.occurrence_table_guard`). Skipping `parsed/` leaves that
guard nothing to refuse here; the parse pipeline and the parsed store's publisher still ask it.

Every one of these skips, and the ordinary ones, carries a :class:`SkipKind` beside its reason, set
by the branch that skipped it (`v1-e29-t11`). :attr:`SyncPlan.skipped_reasons` groups by the kind,
because the reason is free text and the publisher's names rows by digest, so no two manifests share
one. The publisher says whether it withholds a manifest or cannot read it, and which requests its
message names (:class:`ManifestWithholding`), so the grouping never reads the message.

## How few HeadObject calls this makes

`list_objects` states no digest, by design, in either implementation — S3's `ListObjectsV2` does not
return one, and a listing that promised digests would cost one `HeadObject` per key
(:mod:`debate_core.application.ports.evidence_store`). So the planner heads only what it must, and
the order of the cheap checks is the whole cost model:

1. **A blob present on both sides is skipped with no head at all.** Its key is its digest.
2. **A named object whose sizes differ is `changed` with no head.** Different sizes, different bytes.
3. **A named object the journal already recorded at this digest is skipped with no remote head.**
4. Only what is left — a named object present on both sides, at the same size, not journaled — costs
   one `HeadObject`.

For the corpus this was built for that means a first sync heads nothing (everything is new), and a
repeat sync of an unchanged store heads nothing either (everything is journaled). The heads are paid
for exactly by manifests and reports that were rewritten since the last run, which is a handful.

## Resuming

:class:`SyncJournal` is an append-only JSONL file per environment recording every transfer that
completed *and verified*. A run appends a line and flushes it before moving to the next object, so a
sync killed halfway leaves a journal that is accurate about everything it claims.

The journal never on its own decides that an object does not need transferring. An object is skipped
only when it is *both* present at the destination in this run's listing and journaled at the digest
this run would send. That ordering matters: a journal is a record of what this machine did, and a
bucket someone has since emptied must still re-fill, so the listing is the authority on presence and
the journal is only allowed to make the digest check free.

## Failures

A transfer that fails marks that object `failed` and the run continues, because 2,300 objects should
not be abandoned over one of them; the report carries every failure and the command exits non-zero.
The exceptions are :class:`~debate_core.application.errors.StoreCredentialsExpired`,
:class:`~debate_core.application.errors.StoreAccessDenied` and
:class:`~debate_core.application.errors.StoreProfileNotConfigured`
(:data:`~debate_core.application.errors.STORE_ERRORS_TRUE_OF_EVERY_OBJECT`), which end the run
immediately: they will be true of every remaining object, and 2,300 copies of "your SSO session
expired" is not a report.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from debate_core.application.caselist.manifest import MANIFEST_DIRECTORY
from debate_core.application.caselist.suppression import is_suppression_key, load_suppression_state
from debate_core.application.errors import (
    STORE_ERRORS_TRUE_OF_EVERY_OBJECT,
    BlobIntegrityError,
    DomainError,
    NotFound,
    error_code_of,
    reported_error_message,
)
from debate_core.application.ports.evidence_store import (
    EvidenceObjectStore,
    ObjectInfo,
    ObjectKey,
    validate_object_key,
)
from debate_core.application.ports.parsed_store import PARSED_PREFIX
from debate_core.application.ports.providers import Clock
from debate_core.application.ports.run_state import RUN_STATE_PREFIX
from debate_core.application.ports.suppression import SuppressionList, SuppressionState
from debate_core.domain import Sha256Hex

__all__ = [
    "BLOB_KEY_SEGMENT",
    "EVIDENCE_PREFIXES",
    "JOURNAL_DIRECTORY",
    "PARSED_STORE_PREFIX",
    "RUN_LOCK_AND_STATE_PREFIX",
    "EvidenceSyncService",
    "HeldBackDigests",
    "JournalEntry",
    "ManifestWithholding",
    "PlannedObject",
    "SkipKind",
    "SkippedReason",
    "StaleParsedCopy",
    "SyncAction",
    "SyncDirection",
    "SyncJournal",
    "SyncKeyspace",
    "SyncPlan",
    "SyncReport",
    "TransferOutcome",
    "UnsyncableKeyspace",
    "WithheldManifests",
]

EVIDENCE_PREFIXES: tuple[str, ...] = (
    "raw/",
    "parsed/",
    "files/",
    "manifests/",
    "reports/",
    "uploads/",
    "exports/",
    "quarantine/",
)
"""The bucket's documented top-level prefixes, in the order `evidence-store-layout.md` lists them.

The same list as `local.evidence_prefixes` in `infrastructure/modules/evidence_bucket/main.tf`, and
it is here for a reason that is not tidiness: that list is what the `EvidenceOperator` permission
set may call `ListBucket` on, **one prefix at a time**, so listing the bucket *root* is denied. A
planner that asked for every key under `""` would get `AccessDenied` against the real bucket while
passing every test against moto, which grants everything. So an unfiltered run lists these eight in
turn, and an object whose key is under none of them is reported and not transferred.
"""

type WithheldManifests = Callable[[ObjectInfo, SuppressionState], Awaitable[ManifestWithholding | None]]
"""Why `caselist publish` withholds a local manifest, or `None` when it does not (`v1-e30-t25`).

:func:`~debate_core.application.caselist.publish_service.withheld_manifest_reason` over this machine's
store is the one the composition root passes. Given the local listing's entry for the manifest and
the suppression state the plan read.
"""

type HeldBackDigests = Callable[[SuppressionState], Awaitable[frozenset[Sha256Hex]]]
"""The digests a push leaves out because only rows at a held path name them (`v1-e30-t22`).

:func:`~debate_core.application.caselist.evidence_listing.held_back_digests` over this machine's
store is the one the composition root passes. Given the suppression state the plan read.
"""

BLOB_KEY_SEGMENT = "sha256/"
"""The segment that marks the content-addressed part of a key, as both stores build it.

`<prefix>/sha256/<ab>/<cd>/<digest>` in the bucket, `blobs/sha256/<ab>/<cd>/<digest>` on disk. A
:class:`SyncKeyspace` is told whether it is content-addressed rather than sniffing for this, but the
constant is what :meth:`SyncKeyspace.digest_of_key` reads a digest back out of a key with.
"""

JOURNAL_DIRECTORY = Path("sync-journal")
"""Where the journals live inside the data directory: `<data_dir>/sync-journal/<env>.jsonl`.

A sibling of `objects/` and `blobs/` rather than a file inside either, so that the record of a sync
can never be mistaken for something the sync is supposed to move.
"""

PARSED_STORE_PREFIX = f"{PARSED_PREFIX}/"
"""The parsed card store's prefix, which a sync plans `skipped` either way (`v1-e29-t12`).

`caselist parse --publish` publishes it from `<data_dir>/parsed/`; see this module's docstring.
"""


RUN_LOCK_AND_STATE_PREFIX = "reports/sync/"
"""The weekly run's lock and state, which a sync plans `skipped` either way (`v1-e40-t27`).

`RUN_LOCK_KEY`, every `state_key`, the backfile ledger and `LANDSCAPE_STATE_PREFIX` are under it, which
`test_evidence_sync_leaves_the_run_state_alone.py` checks from those constants. With its slash, so that
`reports/sync-runs/` and `reports/sync-run-details/`, the run records, are not.
"""


class SyncDirection(StrEnum):
    """Which way evidence is moving."""

    PUSH = "push"
    """Local store to bucket. What publishing evidence is."""

    PULL = "pull"
    """Bucket to local store. What a second machine joining the team does."""

    @property
    def opposite(self) -> SyncDirection:
        return SyncDirection.PULL if self is SyncDirection.PUSH else SyncDirection.PUSH


class SyncAction(StrEnum):
    """What a sync decided about one object. The table in this module's docstring is the rule."""

    NEW = "new"
    """Absent at the destination; will be transferred."""

    CHANGED = "changed"
    """Present at the destination with different bytes; will be overwritten. Named objects only."""

    SKIPPED = "skipped"
    """Present at the destination and identical, outside the documented prefixes, or one of the
    things a sync never moves; :class:`SkipKind` says which."""

    WOULD_DELETE = "would_delete"
    """At the destination and not at the source. Reported; V1 never deletes."""

    MISMATCHED = "mismatched"
    """A content-addressed key whose two sides differ. Never written over; fails the run."""


class SkipKind(StrEnum):
    """Why the planner skipped an object, as one stable word a summary can group by (`v1-e29-t11`).

    :attr:`PlannedObject.reason` is free text, and some reasons carry specifics: the publisher's
    message names rows by digest and request id. Grouping by that text would give one group per
    object, so every `skipped` object also carries one of these, and the `skipped_reasons` breakdown
    of `store sync --json` is grouped by it. The reason text stays the plan's own; this names its kind.
    """

    IDENTICAL = "identical"
    """The destination already holds these bytes: the same digest, or a blob's key on both sides."""

    JOURNALED = "journaled"
    """Present at the destination, and the journal recorded this digest as transferred."""

    HELD_ONLY_BLOB = "held_only_blob"
    """A push: a blob only manifest rows at a path a removal holds name (`v1-e30-t22`)."""

    WITHHELD_MANIFEST = "withheld_manifest"
    """A push: a manifest `caselist publish` withholds for its rows (`v1-e30-t25`)."""

    UNREADABLE_MANIFEST = "unreadable_manifest"
    """A push: a manifest `caselist publish` cannot read, and so refuses whole (`v1-e30-t25`)."""

    SUPPRESSED_SOURCE = "suppressed_source"
    """A blob whose digest is on the removal suppression list, either way (`v1-e30-t07`)."""

    SUPPRESSION_RECORD = "suppression_record"
    """Under `manifests/_suppression/`, which only `caselist remove` and `unsuppress` append to."""

    PARSED_STORE = "parsed_store"
    """Under `parsed/`, either way and on either side, which only `caselist parse --publish` publishes
    (`v1-e29-t12`)."""

    RUN_STATE = "run_state"
    """Under `manifests/_run-state/`, either way and on either side: the run-state bundle, which a
    bucket-mode run, the seed and a removal write, and nothing copies (`v1-e40-t04`)."""

    RUN_LOCK_AND_STATE = "run_lock_and_state"
    """Under `reports/sync/`, either way and on either side: the weekly run's lock, its state files and
    the landscape's state, which the run and its seeds write, and nothing copies (`v1-e40-t27`)."""

    ANOTHER_KEYSPACE = "another_keyspace"
    """A key another keyspace's longer prefix owns, so that one plans it and this one moves nothing."""

    UNDOCUMENTED_PREFIX = "undocumented_prefix"
    """A key under none of :data:`EVIDENCE_PREFIXES`."""


PUBLISHER_SKIP_KINDS: frozenset[SkipKind] = frozenset(
    {SkipKind.WITHHELD_MANIFEST, SkipKind.UNREADABLE_MANIFEST}
)
"""The kinds whose reason is the publisher's message, which the breakdown carries word for word."""

KEY_PREFIX_LENGTH = 12
"""How much of a key the breakdown shows: `manifests/hs`, `raw/caselist`, `files/hsld26`.

Short enough that a key under any of :data:`EVIDENCE_PREFIXES` is cut before anything after its
caselist or tenant segment, which is where a built file's name would start.
"""

KEY_PREFIXES_PER_REASON = 3
"""At most this many distinct key prefixes per kind of skip."""


class UnsyncableKeyspace(DomainError):
    """A keyspace was asked to sync something it has no mapping for.

    Raised when the local blob tree holds objects and no remote prefix was given for them: a blob's
    prefix says which corpus it belongs to (`raw/caselist/hsld26`, `raw/openev/2026`), and only the
    caller knows that. Guessing would file a season's disclosures under the wrong archive.
    """


# ------------------------------------------------------------------------------------------------
# What a sync is between
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SyncKeyspace:
    """One local store and one remote store holding the same objects under related keys.

    A run has one of these per local tree. The mapping is a prefix and nothing else: the local key
    `sha256/ab/cd/abcd…` is the remote key `raw/caselist/hsld26/sha256/ab/cd/abcd…`, and a named
    object's local key `manifests/hsld26/2026-09-15.jsonl` is that key in the bucket too
    (:attr:`remote_prefix` empty).

    Args:
        name: What this keyspace is, for the summary and the journal: `objects`, `blobs`.
        local: The store on this machine.
        remote: The store in the bucket.
        remote_prefix: What the remote side adds in front of every local key. Normalised to end in
            `/` unless it is empty.
        content_addressed: True when a key states the digest of its own bytes, which is what makes
            a diff a key-set comparison and makes an overwrite a refusal.
        local_path_for: Optional. Given a local key, the file that key is stored at, so a transfer
            can stream the real file instead of staging a copy of it. The filesystem store's
            `path_for` is what this is; a store that cannot answer leaves it `None` and transfers
            are staged through a temporary file instead.
    """

    name: str
    local: EvidenceObjectStore
    remote: EvidenceObjectStore
    remote_prefix: str = ""
    content_addressed: bool = False
    local_path_for: Callable[[ObjectKey], Path] | None = None

    def __post_init__(self) -> None:
        if self.remote_prefix and not self.remote_prefix.endswith("/"):
            object.__setattr__(self, "remote_prefix", self.remote_prefix + "/")
        if self.remote_prefix:
            validate_object_key(self.remote_prefix.rstrip("/"))

    def remote_key(self, local_key: ObjectKey) -> ObjectKey:
        """The key `local_key` has in the bucket."""
        return f"{self.remote_prefix}{local_key}"

    def local_key(self, remote_key: ObjectKey) -> ObjectKey:
        """The key `remote_key` has on disk. Raises :class:`ValueError` for a key not in this space."""
        if not remote_key.startswith(self.remote_prefix):
            raise ValueError(f"{remote_key!r} is not in the {self.name} keyspace")
        return remote_key[len(self.remote_prefix) :]

    def holds(self, remote_key: ObjectKey) -> bool:
        """Whether `remote_key` belongs to this keyspace."""
        return remote_key.startswith(self.remote_prefix)

    def digest_of_key(self, local_key: ObjectKey) -> Sha256Hex | None:
        """The digest a content-addressed key states, or `None` when the key states none.

        `sha256/ab/cd/abcd…def0` is the digest `abcd…def0`. Read from the last segment rather than
        reassembled from the fan-out, because the fan-out repeats bytes the digest already has.
        """
        if not self.content_addressed:
            return None
        _, _, tail = local_key.partition(BLOB_KEY_SEGMENT)
        candidate = tail.rsplit("/", 1)[-1]
        return candidate if len(candidate) == 64 else None


# ------------------------------------------------------------------------------------------------
# The plan and the report
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ManifestWithholding:
    """Why `caselist publish` would not upload one local manifest: its answer to a push (`v1-e30-t25`).

    :func:`~debate_core.application.caselist.publish_service.withheld_manifest_reason` builds it.
    The message is the publisher's own, which a push plans as the skip's reason word for word.
    """

    message: str
    """The publisher's words: the rows by digest and the requests holding their paths, or the
    refusal of a manifest it cannot read, which names the key and the line number."""
    unreadable: bool = False
    """True when the publisher cannot read the manifest at all, rather than withholding it for rows."""
    request_ids: tuple[str, ...] = ()
    """The removal requests :attr:`message` names, sorted: the removal to run again."""


@dataclass(frozen=True, slots=True)
class PlannedObject:
    """One object and what the planner decided about it."""

    keyspace: str
    local_key: ObjectKey
    remote_key: ObjectKey
    action: SyncAction
    size: int
    """Bytes at the source, or at the destination for :attr:`SyncAction.WOULD_DELETE`."""
    reason: str
    """Short, stable English for why: `absent at the destination`, `journaled at this digest`."""
    sha256: Sha256Hex | None = None
    """The source digest, when the planner had to work it out. `None` when it did not need to."""
    skip_kind: SkipKind | None = None
    """What kind of skip this is, for :attr:`SyncAction.SKIPPED` and nothing else."""
    request_ids: tuple[str, ...] = ()
    """The removal requests the publisher's reason names, for a manifest it withholds."""

    def __post_init__(self) -> None:
        if (self.action is SyncAction.SKIPPED) is (self.skip_kind is None):
            raise ValueError(
                f"{self.remote_key} is planned {self.action.value} with skip_kind {self.skip_kind}: a "
                "skip carries the kind of reason it was skipped for, and nothing else carries one"
            )

    @property
    def transfers(self) -> bool:
        """Whether executing the plan moves this object's bytes."""
        return self.action in (SyncAction.NEW, SyncAction.CHANGED)


@dataclass(frozen=True, slots=True)
class SkippedReason:
    """Every object one plan skipped for one kind of reason, as `store sync --json` reports it."""

    kind: SkipKind
    count: int
    key_prefixes: tuple[str, ...]
    """Up to three distinct 12-character key prefixes, in key order."""
    messages: tuple[str, ...] = ()
    """The publisher's message for each object, word for word, for the two publisher kinds only."""
    request_ids: tuple[str, ...] = ()
    """The removal requests those messages name, sorted, for the two publisher kinds only."""

    def as_json(self) -> dict[str, int | list[str]]:
        """The entry under this kind's name in `store sync --json`'s `skipped_reasons`."""
        entry: dict[str, int | list[str]] = {"count": self.count, "key_prefixes": list(self.key_prefixes)}
        if self.kind in PUBLISHER_SKIP_KINDS:
            entry["messages"] = list(self.messages)
            entry["request_ids"] = list(self.request_ids)
        return entry


@dataclass(frozen=True, slots=True)
class SyncPlan:
    """Everything a sync would do, before it does any of it.

    A `--dry-run` prints this and stops. An apply hands it to
    :meth:`EvidenceSyncService.execute`, which transfers exactly the objects in it and nothing the
    planner did not name.
    """

    direction: SyncDirection
    prefix: str
    """The remote prefix this run was filtered to; empty for the whole store."""
    objects: tuple[PlannedObject, ...]
    remote_head_requests: int = 0
    """`HeadObject` calls the planning itself made. The number this module works to keep small."""

    def of(self, *actions: SyncAction) -> tuple[PlannedObject, ...]:
        """Every planned object with one of these actions, in key order."""
        wanted = set(actions)
        return tuple(planned for planned in self.objects if planned.action in wanted)

    def count(self, action: SyncAction) -> int:
        return sum(1 for planned in self.objects if planned.action is action)

    def bytes_for(self, action: SyncAction) -> int:
        return sum(planned.size for planned in self.objects if planned.action is action)

    @property
    def transfers(self) -> tuple[PlannedObject, ...]:
        """What executing this plan would move, in key order."""
        return tuple(planned for planned in self.objects if planned.transfers)

    @property
    def bytes_to_transfer(self) -> int:
        return sum(planned.size for planned in self.transfers)

    @property
    def counts(self) -> dict[str, int]:
        """One count per action, always all five keys, for the summary and the `--json` payload."""
        return {action.value: self.count(action) for action in SyncAction}

    @property
    def byte_counts(self) -> dict[str, int]:
        return {action.value: self.bytes_for(action) for action in SyncAction}

    @property
    def skipped_reasons(self) -> tuple[SkippedReason, ...]:
        """One entry per kind of skip this plan has, in :class:`SkipKind`'s order (`v1-e29-t11`).

        Grouped by :attr:`PlannedObject.skip_kind`, never by the reason's text, which for a manifest
        the publisher withholds is different for every manifest. A kind the plan has no skip of is
        absent, so a pull simply has no push-only kind.
        """
        skipped = self.of(SyncAction.SKIPPED)
        return tuple(
            _skipped_reason(kind, [planned for planned in skipped if planned.skip_kind is kind])
            for kind in SkipKind
            if any(planned.skip_kind is kind for planned in skipped)
        )


@dataclass(frozen=True, slots=True)
class StaleParsedCopy:
    """What an earlier `store sync --pull` copied of the bucket's `parsed/` onto this machine (`v1-e29-t12`).

    `<data_dir>/objects/parsed/`, which no reader opens: the parsed store is `<data_dir>/parsed/`.
    A dry run reports it for the operator to remove; nothing in this module deletes it, and it is
    never journaled. A count and the directory, never a file's name.
    """

    directory: Path
    files: int


@dataclass(frozen=True, slots=True)
class TransferOutcome:
    """What actually happened to one object the plan asked for."""

    planned: PlannedObject
    transferred: bool
    sha256: Sha256Hex | None = None
    """The digest that was verified at the destination, when the transfer succeeded."""
    error_code: str | None = None
    """The failure's class name in upper snake case, or `None`. Never a credential, never content."""
    error_message: str | None = None
    """Why it failed, for a person. An error this project did not write is named by its class and an
    `OSError` by its errno too, never by its text, which can quote a path on this machine
    (:func:`~debate_core.application.errors.reported_error_message`, `v1-e29-t09`)."""

    @property
    def key(self) -> ObjectKey:
        return self.planned.remote_key


@dataclass(frozen=True, slots=True)
class SyncReport:
    """What a sync did, as both the operator and a scheduled consumer need it."""

    plan: SyncPlan
    applied: bool
    """False for a dry run, where nothing was transferred and the plan is the whole report."""
    outcomes: tuple[TransferOutcome, ...] = ()
    journal_path: Path | None = None

    @property
    def transferred(self) -> tuple[TransferOutcome, ...]:
        return tuple(outcome for outcome in self.outcomes if outcome.transferred)

    @property
    def failed(self) -> tuple[TransferOutcome, ...]:
        return tuple(outcome for outcome in self.outcomes if not outcome.transferred)

    @property
    def bytes_transferred(self) -> int:
        return sum(outcome.planned.size for outcome in self.transferred)

    @property
    def succeeded(self) -> bool:
        """True when nothing failed and no content-addressed key was found mismatched.

        A mismatch is a failure of the run even in a dry run: the two stores disagree about bytes
        that are named by their own digest, and no amount of transferring fixes that.
        """
        return not self.failed and self.plan.count(SyncAction.MISMATCHED) == 0


# ------------------------------------------------------------------------------------------------
# The journal
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class JournalEntry:
    """One verified transfer, as one line of JSON.

    Deliberately small and deliberately not a key-value store: an append-only log of facts is the
    one shape that is still correct after the process is killed between two of them.
    """

    finished_at: str
    direction: SyncDirection
    keyspace: str
    key: ObjectKey
    """The *local* key, so a journal stays readable if the remote prefix of a run ever changes."""
    sha256: Sha256Hex
    size: int
    remote: str
    """What the other side was: the bucket name. Never a credential and never a profile."""

    def as_json(self) -> dict[str, str | int]:
        return {
            "finished_at": self.finished_at,
            "direction": self.direction.value,
            "keyspace": self.keyspace,
            "key": self.key,
            "sha256": self.sha256,
            "size": self.size,
            "remote": self.remote,
        }

    @classmethod
    def from_json(cls, row: Mapping[str, object]) -> JournalEntry | None:
        """Read one line back, or `None` if it is not a usable entry.

        A journal is a file on an operator's disk that a killed process was writing to. A truncated
        last line, or a line from a future version with a field this one does not know, is ordinary
        and is skipped: the cost of ignoring an entry is one object transferred again, and the cost
        of trusting a malformed one is an object that never is.
        """
        try:
            direction = SyncDirection(str(row["direction"]))
            return cls(
                finished_at=str(row["finished_at"]),
                direction=direction,
                keyspace=str(row["keyspace"]),
                key=str(row["key"]),
                sha256=str(row["sha256"]),
                size=int(row["size"]),  # pyright: ignore[reportArgumentType]
                remote=str(row["remote"]),
            )
        except (KeyError, TypeError, ValueError):
            return None


class SyncJournal:
    """The append-only record of what has already been transferred and verified, per environment.

    One file, `<data_dir>/sync-journal/<environment>.jsonl`, opened at the start of a run and
    appended to as objects land. Reading it is what makes an interrupted sync resume cheaply; see
    this module's docstring for why reading it is never on its own a reason to skip anything.

    Entries recorded against a different bucket are ignored on load rather than deleted, so that
    pointing dev's data directory at a second bucket does not silently inherit the first one's
    record — and so that switching back does not lose it.
    """

    def __init__(self, path: Path | None, *, remote: str) -> None:
        self._path = path
        self._remote = remote
        self._verified: dict[tuple[str, SyncDirection, ObjectKey], Sha256Hex] = {}
        self._entries = 0
        if path is not None and path.is_file():
            self._load(path)

    @classmethod
    def open(cls, data_dir: Path, *, environment: str, remote: str) -> SyncJournal:
        """The journal for one environment's data directory, loaded if it exists."""
        return cls(Path(data_dir) / JOURNAL_DIRECTORY / f"{environment}.jsonl", remote=remote)

    @classmethod
    def unwritten(cls, *, remote: str = "") -> SyncJournal:
        """A journal that remembers nothing and writes nothing: what a dry run uses."""
        return cls(None, remote=remote)

    @property
    def path(self) -> Path | None:
        """Where entries are appended, or `None` for an unwritten journal."""
        return self._path

    @property
    def entry_count(self) -> int:
        """How many usable entries for this bucket the journal held when it was opened."""
        return self._entries

    def verified_digest(self, *, keyspace: str, direction: SyncDirection, key: ObjectKey) -> Sha256Hex | None:
        """The digest this journal says was last transferred for `key`, or `None`."""
        return self._verified.get((keyspace, direction, key))

    def record(self, entry: JournalEntry) -> None:
        """Append one verified transfer and make sure it has reached the disk.

        Flushed and `fsync`ed per entry rather than per run. A journal is only worth having if it
        is accurate after the thing that made it stop was not a clean exit, and the cost — one
        small synchronous write per object — is nothing beside the transfer it follows.
        """
        self._verified[(entry.keyspace, entry.direction, entry.key)] = entry.sha256
        self._entries += 1
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry.as_json(), ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def _load(self, path: Path) -> None:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            entry = JournalEntry.from_json(row)  # pyright: ignore[reportUnknownArgumentType]
            if entry is None or entry.remote != self._remote:
                continue
            self._verified[(entry.keyspace, entry.direction, entry.key)] = entry.sha256
            self._entries += 1


# ------------------------------------------------------------------------------------------------
# The service
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Side:
    """One direction's source and destination, so the planner is written once rather than twice."""

    source: EvidenceObjectStore
    destination: EvidenceObjectStore
    source_key: Callable[[ObjectKey], ObjectKey]
    destination_key: Callable[[ObjectKey], ObjectKey]


class EvidenceSyncService:
    """Plans and executes a sync between the local evidence store and the environment's bucket.

    Built by the composition root with the keyspaces for this run and the journal for this
    environment; it reads no settings, resolves no environment and knows no bucket name
    (architecture proposal §6). `debate-research store` is the only caller in V1, and it does
    nothing this class does not do for it.

    ::

        service = EvidenceSyncService(
            keyspaces=(named_objects, blobs),
            suppression=suppression_list,
            journal=SyncJournal.open(data_dir, environment="dev", remote=bucket),
        )
        plan = await service.plan(prefix="manifests/", direction=SyncDirection.PUSH)
        report = await service.execute(plan)

    Args:
        keyspaces: The local/remote pairs this run covers, in the order a summary lists them.
        suppression: The removal suppression list. Required: a sync cannot be planned without it.
        journal: Where verified transfers are recorded and read back from. A dry run is given
            :meth:`SyncJournal.unwritten`, which remembers nothing.
        remote_name: The bucket, for the journal's entries. Never a credential.
        held_back: The digests a push leaves out because only rows at a held path name them
            (:data:`HeldBackDigests`, `v1-e30-t22`). Without it, none is left out.
        withheld_manifests: Why the publisher withholds a manifest a push would send
            (:data:`WithheldManifests`, `v1-e30-t25`). Without it, none is left out.
        clock: Supplies the journal's timestamps. Optional, and the only clock in this package that
            has a default: a journal timestamp is operational bookkeeping an operator reads, not
            provenance a card depends on. A test that asserts on journal contents injects
            :class:`~debate_core.testing.fakes.clock_and_ids.FixedClock`.
    """

    def __init__(
        self,
        *,
        keyspaces: Sequence[SyncKeyspace],
        suppression: SuppressionList,
        journal: SyncJournal | None = None,
        remote_name: str = "",
        clock: Clock | None = None,
        held_back: HeldBackDigests | None = None,
        withheld_manifests: WithheldManifests | None = None,
    ) -> None:
        if not keyspaces:
            raise ValueError("a sync needs at least one keyspace")
        self._keyspaces = tuple(keyspaces)
        self._suppression = suppression
        self._journal = journal if journal is not None else SyncJournal.unwritten(remote=remote_name)
        self._remote_name = remote_name
        self._clock = clock
        self._held_back = held_back
        self._withheld_manifests = withheld_manifests

    @property
    def keyspaces(self) -> tuple[SyncKeyspace, ...]:
        return self._keyspaces

    @property
    def journal(self) -> SyncJournal:
        return self._journal

    # --------------------------------------------------------------------------------------
    # Planning
    # --------------------------------------------------------------------------------------

    async def plan(self, *, prefix: str = "", direction: SyncDirection = SyncDirection.PUSH) -> SyncPlan:
        """Work out what this sync would do, without transferring anything.

        `prefix` filters by *remote* key, which is the key an operator reads in a runbook and in
        the console: `manifests/hsld26/` means those manifests whichever local directory they are
        in. An empty prefix means the whole store, which is listed as the eight documented prefixes
        in turn rather than as the bucket root — see :data:`EVIDENCE_PREFIXES`.

        Raises :class:`UnsyncableKeyspace` when a keyspace has local objects and no remote prefix
        to put them under.
        """
        planned: list[PlannedObject] = []
        heads = 0
        suppression = await load_suppression_state(self._suppression)
        held_back = (
            await self._held_back(suppression)
            if self._held_back is not None and direction is SyncDirection.PUSH
            else frozenset[Sha256Hex]()
        )
        for keyspace in self._keyspaces:
            objects, keyspace_heads = await self._plan_keyspace(
                keyspace, prefix, direction, suppression, held_back
            )
            planned.extend(objects)
            heads += keyspace_heads
        planned.sort(key=lambda entry: (entry.keyspace, entry.remote_key))
        return SyncPlan(
            direction=direction,
            prefix=prefix,
            objects=tuple(planned),
            remote_head_requests=heads,
        )

    async def _plan_keyspace(
        self,
        keyspace: SyncKeyspace,
        prefix: str,
        direction: SyncDirection,
        suppression: SuppressionState,
        held_back: frozenset[Sha256Hex],
    ) -> tuple[list[PlannedObject], int]:
        local_filter = _local_filter_for(keyspace, prefix)
        if local_filter is None:
            return [], 0

        local = {info.key: info for info in await keyspace.local.list_objects(local_filter)}
        remote = {
            keyspace.local_key(info.key): info
            for info in await self._list_remote(keyspace, local_filter)
            if self._owner_of(info.key) is keyspace
        }
        self._refuse_unmapped_blobs(keyspace, local)

        side = _side_for(keyspace, direction)
        source = local if direction is SyncDirection.PUSH else remote
        destination = remote if direction is SyncDirection.PUSH else local

        planned: list[PlannedObject] = []
        heads = 0
        for key in sorted(source):
            entry, cost = await self._classify(
                keyspace, side, key, source[key], destination.get(key), suppression, held_back
            )
            if direction is SyncDirection.PUSH and entry.transfers:
                entry = await self._unless_withheld(keyspace, entry, source[key], suppression)
            planned.append(entry)
            heads += cost
        planned.extend(
            _only_at_the_destination(keyspace, key, destination[key].size)
            for key in sorted(set(destination) - set(source))
        )
        return planned, heads

    async def _classify(
        self,
        keyspace: SyncKeyspace,
        side: _Side,
        key: ObjectKey,
        source: ObjectInfo,
        destination: ObjectInfo | None,
        suppression: SuppressionState,
        held_back: frozenset[Sha256Hex],
    ) -> tuple[PlannedObject, int]:
        """Decide one object's action, spending as few `HeadObject` calls as the answer allows."""
        remote_key = keyspace.remote_key(key)
        if is_suppression_key(remote_key):
            return (
                _planned(
                    keyspace,
                    key,
                    SyncAction.SKIPPED,
                    source.size,
                    "the suppression list and removal log are appended to by caselist remove only",
                    skip_kind=SkipKind.SUPPRESSION_RECORD,
                ),
                0,
            )
        if _is_parsed_store_key(remote_key):
            return _parsed_store_skip(keyspace, key, source.size), 0
        if _is_run_state_key(remote_key):
            return _run_state_skip(keyspace, key, source.size), 0
        if _is_run_lock_and_state_key(remote_key):
            return _run_lock_and_state_skip(keyspace, key, source.size), 0
        if keyspace.content_addressed:
            digest = keyspace.digest_of_key(key)
            if digest is not None and suppression.suppresses_source(digest):
                return (
                    _planned(
                        keyspace,
                        key,
                        SyncAction.SKIPPED,
                        source.size,
                        "on the removal suppression list",
                        digest,
                        skip_kind=SkipKind.SUPPRESSED_SOURCE,
                    ),
                    0,
                )
            if digest is not None and digest in held_back:
                return (
                    _planned(
                        keyspace,
                        key,
                        SyncAction.SKIPPED,
                        source.size,
                        "named only by manifest rows at a path a removal holds",
                        digest,
                        skip_kind=SkipKind.HELD_ONLY_BLOB,
                    ),
                    0,
                )
        owner = self._owner_of(remote_key)
        if owner is not None and owner is not keyspace:
            # Two keyspaces can spell one bucket key — a blob filed under `objects/raw/…` on disk
            # would. The more specific prefix owns it, so this one reports it and moves nothing,
            # rather than both of them planning the same upload.
            return (
                _planned(
                    keyspace,
                    key,
                    SyncAction.SKIPPED,
                    source.size,
                    f"in the {owner.name} keyspace, not this one",
                    skip_kind=SkipKind.ANOTHER_KEYSPACE,
                ),
                0,
            )
        if not _is_documented_prefix(remote_key):
            return (
                _planned(
                    keyspace,
                    key,
                    SyncAction.SKIPPED,
                    source.size,
                    "not under a documented evidence prefix",
                    skip_kind=SkipKind.UNDOCUMENTED_PREFIX,
                ),
                0,
            )

        if destination is None:
            digest = keyspace.digest_of_key(key)
            return _planned(
                keyspace, key, SyncAction.NEW, source.size, "absent at the destination", digest
            ), 0

        if keyspace.content_addressed:
            # The key is the digest, so identical keys are identical bytes and no store is asked
            # anything. Different sizes under one digest means one side is damaged: it is reported
            # and never written over, whichever side is the source.
            if destination.size != source.size:
                return (
                    _planned(
                        keyspace,
                        key,
                        SyncAction.MISMATCHED,
                        source.size,
                        f"content-addressed key holds {destination.size} bytes at the destination, "
                        f"{source.size} at the source",
                        keyspace.digest_of_key(key),
                    ),
                    0,
                )
            return (
                _planned(
                    keyspace,
                    key,
                    SyncAction.SKIPPED,
                    source.size,
                    "already stored under this digest",
                    keyspace.digest_of_key(key),
                    skip_kind=SkipKind.IDENTICAL,
                ),
                0,
            )

        if destination.size != source.size:
            return _planned(keyspace, key, SyncAction.CHANGED, source.size, "different size"), 0

        source_digest = (await side.source.head(side.source_key(key))).sha256
        journaled = self._journal.verified_digest(
            keyspace=keyspace.name, direction=_direction_of(side, keyspace), key=key
        )
        if source_digest is not None and journaled == source_digest:
            return (
                _planned(
                    keyspace,
                    key,
                    SyncAction.SKIPPED,
                    source.size,
                    "journaled at this digest",
                    source_digest,
                    skip_kind=SkipKind.JOURNALED,
                ),
                0,
            )

        destination_digest = (await side.destination.head(side.destination_key(key))).sha256
        heads = 1 if side.destination is keyspace.remote else 0
        if source_digest is not None and source_digest == destination_digest:
            return (
                _planned(
                    keyspace,
                    key,
                    SyncAction.SKIPPED,
                    source.size,
                    "identical",
                    source_digest,
                    skip_kind=SkipKind.IDENTICAL,
                ),
                heads,
            )
        reason = "no digest recorded at the destination" if destination_digest is None else "different digest"
        return _planned(keyspace, key, SyncAction.CHANGED, source.size, reason, source_digest), heads

    async def _unless_withheld(
        self, keyspace: SyncKeyspace, entry: PlannedObject, source: ObjectInfo, suppression: SuppressionState
    ) -> PlannedObject:
        """`entry`, or `skipped` with the publisher's reason when it is a manifest a publish withholds.

        Asked only of a named object under `manifests/` that the push would send; `_suppression/` was
        planned `skipped` before this is reached.
        """
        if (
            self._withheld_manifests is None
            or keyspace.content_addressed
            or not entry.remote_key.startswith(f"{MANIFEST_DIRECTORY}/")
        ):
            return entry
        withholding = await self._withheld_manifests(source, suppression)
        if withholding is None:
            return entry
        return _planned(
            keyspace,
            entry.local_key,
            SyncAction.SKIPPED,
            entry.size,
            withholding.message,
            entry.sha256,
            skip_kind=SkipKind.UNREADABLE_MANIFEST if withholding.unreadable else SkipKind.WITHHELD_MANIFEST,
            request_ids=withholding.request_ids,
        )

    async def _list_remote(self, keyspace: SyncKeyspace, local_filter: str) -> tuple[ObjectInfo, ...]:
        """List the remote side, never asking for the bucket root.

        A remote prefix that would be empty is expanded into the eight documented prefixes, because
        that is what the operator's `ListBucket` grant is scoped to (:data:`EVIDENCE_PREFIXES`).
        """
        remote_filter = keyspace.remote_key(local_filter)
        if remote_filter:
            return await keyspace.remote.list_objects(remote_filter)
        found: list[ObjectInfo] = []
        for documented in EVIDENCE_PREFIXES:
            found.extend(await keyspace.remote.list_objects(documented))
        return tuple(sorted(found, key=lambda info: info.key))

    def _refuse_unmapped_blobs(self, keyspace: SyncKeyspace, local: Mapping[ObjectKey, ObjectInfo]) -> None:
        if keyspace.content_addressed and not keyspace.remote_prefix and local:
            raise UnsyncableKeyspace(
                f"the {keyspace.name} keyspace holds {len(local)} object(s) and no remote prefix was "
                "given for them; a content-addressed key needs the prefix that says which corpus it "
                "belongs to, such as raw/caselist/hsld26 or raw/openev/2026 "
                "(docs/architecture/evidence-store-layout.md)"
            )

    # --------------------------------------------------------------------------------------
    # Execution
    # --------------------------------------------------------------------------------------

    async def execute(self, plan: SyncPlan) -> SyncReport:
        """Transfer exactly what `plan` named, verifying each object, and record what landed.

        Objects are transferred in the plan's order, which is by keyspace and then by key, so an
        interrupted run and its resume walk the store the same way and a half-finished sync is a
        prefix of a finished one.

        Every failure but an unusable credential is collected rather than raised: the report names
        each one and :attr:`SyncReport.succeeded` is what the command's exit code comes from.
        """
        by_name = {keyspace.name: keyspace for keyspace in self._keyspaces}
        outcomes: list[TransferOutcome] = []
        for planned in plan.transfers:
            keyspace = by_name[planned.keyspace]
            outcomes.append(await self._transfer(keyspace, planned, plan.direction))
        return SyncReport(
            plan=plan,
            applied=True,
            outcomes=tuple(outcomes),
            journal_path=self._journal.path,
        )

    async def _transfer(
        self, keyspace: SyncKeyspace, planned: PlannedObject, direction: SyncDirection
    ) -> TransferOutcome:
        try:
            digest = await self._move(keyspace, planned, direction)
        except STORE_ERRORS_TRUE_OF_EVERY_OBJECT:
            # True of every remaining object. Ending here is the difference between one line an
            # operator can act on and 2,300 copies of it.
            raise
        except (DomainError, OSError) as failure:
            return TransferOutcome(
                planned=planned,
                transferred=False,
                error_code=error_code_of(failure),
                error_message=reported_error_message(failure),
            )
        self._journal.record(
            JournalEntry(
                finished_at=self._now(),
                direction=direction,
                keyspace=keyspace.name,
                key=planned.local_key,
                sha256=digest,
                size=planned.size,
                remote=self._remote_name,
            )
        )
        return TransferOutcome(planned=planned, transferred=True, sha256=digest)

    async def _move(
        self, keyspace: SyncKeyspace, planned: PlannedObject, direction: SyncDirection
    ) -> Sha256Hex:
        """Move one object and return the digest that was verified at the destination."""
        if direction is SyncDirection.PUSH:
            return await self._push(keyspace, planned)
        return await self._pull(keyspace, planned)

    async def _push(self, keyspace: SyncKeyspace, planned: PlannedObject) -> Sha256Hex:
        """Upload one object, then confirm from the bucket's own head that it holds those bytes."""
        async with _readable_source(keyspace, planned.local_key) as source:
            stored = await keyspace.remote.put_file(planned.remote_key, source)
        uploaded = stored.sha256
        if uploaded is None:  # pragma: no cover - both adapters state the digest they just wrote
            raise BlobIntegrityError(planned.remote_key)
        self._refuse_unexpected_digest(keyspace, planned, uploaded)

        # Acceptance criterion 2: the upload is not believed until the store, asked separately,
        # says it holds those bytes. `put_file` returns what it sent; this is what arrived.
        recorded = (await keyspace.remote.head(planned.remote_key)).sha256
        if recorded is None or recorded != uploaded:
            raise BlobIntegrityError(planned.remote_key, recorded)
        return uploaded

    async def _pull(self, keyspace: SyncKeyspace, planned: PlannedObject) -> Sha256Hex:
        """Download one object, and let nothing into the local store that has not been checked.

        `get_file` already re-hashes what it downloaded and refuses to rename it into place when
        it disagrees with the digest the *store recorded* — which is the whole check for a named
        object, and only half of it for a content-addressed one. A blob's authority is the digest
        in its own key, and the remote store does not know that key means anything. So a blob is
        downloaded to a staging file, checked against its key, and only then put into the local
        tree; downloading it straight to its final path would put an object that is not what it
        claims to be into the evidence store and report the failure afterwards.
        """
        direct = keyspace.local_path_for
        if direct is not None and not keyspace.content_addressed:
            landed = await keyspace.remote.get_file(planned.remote_key, direct(planned.local_key))
            digest = _stated_digest(landed, planned.remote_key)
            self._refuse_unexpected_digest(keyspace, planned, digest)
            return digest
        with _staging_file(planned.local_key) as staged:
            landed = await keyspace.remote.get_file(planned.remote_key, staged)
            digest = _stated_digest(landed, planned.remote_key)
            self._refuse_unexpected_digest(keyspace, planned, digest)
            stored = await keyspace.local.put_file(planned.local_key, staged)
        if stored.sha256 is not None and stored.sha256 != digest:  # pragma: no cover - a disk fault
            raise BlobIntegrityError(planned.local_key, stored.sha256)
        return digest

    def _refuse_unexpected_digest(
        self, keyspace: SyncKeyspace, planned: PlannedObject, actual: Sha256Hex
    ) -> None:
        """A content-addressed object must hash to the digest its own key states."""
        expected = keyspace.digest_of_key(planned.local_key)
        if expected is not None and expected != actual:
            raise BlobIntegrityError(planned.remote_key, actual)

    def _now(self) -> str:
        moment = self._clock.now() if self._clock is not None else datetime.now(UTC)
        return moment.isoformat()

    # --------------------------------------------------------------------------------------
    # The stale parsed copy an earlier pull left
    # --------------------------------------------------------------------------------------

    async def stale_parsed_copy(self) -> StaleParsedCopy | None:
        """The `parsed/` copy a pull from before `v1-e29-t12` left in this machine's store, or `None`.

        Read from the local side of each named-object keyspace that can name its files, and never
        acted on: the operator removes it with the command a dry run prints. `None` when no such
        keyspace holds a file under `parsed/`.
        """
        for keyspace in self._keyspaces:
            local_filter = _local_filter_for(keyspace, PARSED_STORE_PREFIX)
            if keyspace.content_addressed or keyspace.local_path_for is None or local_filter is None:
                continue
            held = await keyspace.local.list_objects(local_filter)
            if held:
                return StaleParsedCopy(
                    directory=keyspace.local_path_for(local_filter.rstrip("/")), files=len(held)
                )
        return None

    # --------------------------------------------------------------------------------------
    # The two read-only commands
    # --------------------------------------------------------------------------------------

    async def list_remote(self, prefix: str = "") -> tuple[ObjectInfo, ...]:
        """Every object in the bucket under `prefix`, sorted by key, with no digests.

        An empty prefix lists the documented prefixes in turn rather than the bucket root, which
        the operator credential may not list. Duplicates are collapsed, because two keyspaces over
        one bucket can both see the same object.
        """
        seen: dict[ObjectKey, ObjectInfo] = {}
        walked: set[tuple[int, str]] = set()
        for keyspace in self._keyspaces:
            local_filter = _local_filter_for(keyspace, prefix)
            if local_filter is None:
                continue
            # Two keyspaces over one bucket with the same effective prefix would page the same
            # listing twice. Keyed by the store's identity as well as the prefix, because two
            # keyspaces are only asking the same question if they are asking the same store.
            walk = (id(keyspace.remote), keyspace.remote_key(local_filter))
            if walk in walked:
                continue
            walked.add(walk)
            for info in await self._list_remote(keyspace, local_filter):
                seen.setdefault(info.key, info)
        return tuple(sorted(seen.values(), key=lambda info: info.key))

    async def fetch(self, remote_key: ObjectKey, destination: Path | None = None) -> ObjectInfo:
        """Download one object by its bucket key, verifying it, and return what landed.

        With no `destination` the object goes into the local store at its mapped key, which is
        where a later `sync` would expect to find it. Raises
        :class:`~debate_core.application.errors.NotFound` when no keyspace can place the key, so
        that a mistyped prefix is a named failure rather than a download into the wrong tree.
        """
        validate_object_key(remote_key)
        keyspace = self._keyspace_for(remote_key)
        planned = _planned(
            keyspace,
            keyspace.local_key(remote_key),
            SyncAction.NEW,
            0,
            "requested by key",
            keyspace.digest_of_key(keyspace.local_key(remote_key)),
        )
        if destination is None:
            digest = await self._pull(keyspace, planned)
            return ObjectInfo(key=remote_key, size=0, sha256=digest)
        landed = await keyspace.remote.get_file(remote_key, destination)
        self._refuse_unexpected_digest(keyspace, planned, _stated_digest(landed, remote_key))
        return landed

    def _keyspace_for(self, remote_key: ObjectKey) -> SyncKeyspace:
        """The keyspace that owns `remote_key`, or :class:`NotFound` when none does."""
        owner = self._owner_of(remote_key)
        if owner is None:
            raise NotFound("evidence keyspace", remote_key)
        return owner

    def _owner_of(self, remote_key: ObjectKey) -> SyncKeyspace | None:
        """Which keyspace a bucket key belongs to: the one with the longest matching prefix.

        Prefixes can nest — the named-object keyspace adds nothing to a key and so matches
        everything, while the blob keyspace matches `raw/caselist/hsld26/…` — and exactly one of
        them has to own each key or the planner would count it twice.
        """
        candidates = [keyspace for keyspace in self._keyspaces if keyspace.holds(remote_key)]
        if not candidates:
            return None
        return max(candidates, key=lambda keyspace: len(keyspace.remote_prefix))


# ------------------------------------------------------------------------------------------------
# Module-private helpers
# ------------------------------------------------------------------------------------------------


def _planned(
    keyspace: SyncKeyspace,
    local_key: ObjectKey,
    action: SyncAction,
    size: int,
    reason: str,
    sha256: Sha256Hex | None = None,
    *,
    skip_kind: SkipKind | None = None,
    request_ids: tuple[str, ...] = (),
) -> PlannedObject:
    return PlannedObject(
        keyspace=keyspace.name,
        local_key=local_key,
        remote_key=keyspace.remote_key(local_key),
        action=action,
        size=size,
        reason=reason,
        sha256=sha256,
        skip_kind=skip_kind,
        request_ids=request_ids,
    )


def _parsed_store_skip(keyspace: SyncKeyspace, local_key: ObjectKey, size: int) -> PlannedObject:
    return _planned(
        keyspace,
        local_key,
        SyncAction.SKIPPED,
        size,
        "the parsed store is published by caselist parse --publish only",
        skip_kind=SkipKind.PARSED_STORE,
    )


def _run_state_skip(keyspace: SyncKeyspace, local_key: ObjectKey, size: int) -> PlannedObject:
    return _planned(
        keyspace,
        local_key,
        SyncAction.SKIPPED,
        size,
        "the run-state bundle is written by a bucket-mode run, the seed and a removal only",
        skip_kind=SkipKind.RUN_STATE,
    )


def _run_lock_and_state_skip(keyspace: SyncKeyspace, local_key: ObjectKey, size: int) -> PlannedObject:
    return _planned(
        keyspace,
        local_key,
        SyncAction.SKIPPED,
        size,
        "the weekly run's lock and state are written by the run and its seeds only",
        skip_kind=SkipKind.RUN_LOCK_AND_STATE,
    )


def _only_at_the_destination(keyspace: SyncKeyspace, local_key: ObjectKey, size: int) -> PlannedObject:
    """`would_delete`, except under `parsed/`, `manifests/_run-state/` and `reports/sync/`, skipped on
    either side."""
    if _is_parsed_store_key(keyspace.remote_key(local_key)):
        return _parsed_store_skip(keyspace, local_key, size)
    if _is_run_state_key(keyspace.remote_key(local_key)):
        return _run_state_skip(keyspace, local_key, size)
    if _is_run_lock_and_state_key(keyspace.remote_key(local_key)):
        return _run_lock_and_state_skip(keyspace, local_key, size)
    return _planned(keyspace, local_key, SyncAction.WOULD_DELETE, size, "absent at the source")


def _skipped_reason(kind: SkipKind, skipped: Sequence[PlannedObject]) -> SkippedReason:
    """One kind's entry in the breakdown, from the plan's skips of that kind in key order.

    A key under no documented prefix gives no prefix: it is whatever someone put in the local tree,
    and its first 12 characters can be a school's name. The publisher's messages are the plans'
    reasons as they are, and only the two publisher kinds carry them.
    """
    prefixes: list[str] = []
    for planned in skipped:
        prefix = planned.remote_key[:KEY_PREFIX_LENGTH]
        if _is_documented_prefix(planned.remote_key) and prefix not in prefixes:
            prefixes.append(prefix)
    publisher = kind in PUBLISHER_SKIP_KINDS
    return SkippedReason(
        kind=kind,
        count=len(skipped),
        key_prefixes=tuple(prefixes[:KEY_PREFIXES_PER_REASON]),
        messages=tuple(planned.reason for planned in skipped) if publisher else (),
        request_ids=tuple(sorted({request for planned in skipped for request in planned.request_ids}))
        if publisher
        else (),
    )


def _side_for(keyspace: SyncKeyspace, direction: SyncDirection) -> _Side:
    """Which store is read and which is written, and how a local key is spelled at each."""
    if direction is SyncDirection.PUSH:
        return _Side(
            source=keyspace.local,
            destination=keyspace.remote,
            source_key=lambda key: key,
            destination_key=keyspace.remote_key,
        )
    return _Side(
        source=keyspace.remote,
        destination=keyspace.local,
        source_key=keyspace.remote_key,
        destination_key=lambda key: key,
    )


def _direction_of(side: _Side, keyspace: SyncKeyspace) -> SyncDirection:
    return SyncDirection.PUSH if side.source is keyspace.local else SyncDirection.PULL


def _local_filter_for(keyspace: SyncKeyspace, prefix: str) -> str | None:
    """The local-key prefix that `prefix` selects in this keyspace, or `None` for no overlap.

    Two ways a keyspace can intersect a remote filter: the filter is inside the keyspace
    (`raw/caselist/hsld26/sha256/ab` inside `raw/caselist/hsld26/`), or the keyspace is inside the
    filter (`raw/caselist/hsld26/` inside `raw/`). Anything else selects nothing from it.
    """
    if not prefix:
        return ""
    if prefix.startswith(keyspace.remote_prefix):
        return prefix[len(keyspace.remote_prefix) :]
    if keyspace.remote_prefix.startswith(prefix):
        return ""
    return None


def _is_documented_prefix(remote_key: ObjectKey) -> bool:
    return any(remote_key.startswith(documented) for documented in EVIDENCE_PREFIXES)


def _is_parsed_store_key(remote_key: ObjectKey) -> bool:
    return remote_key.startswith(PARSED_STORE_PREFIX)


def _is_run_state_key(remote_key: ObjectKey) -> bool:
    return remote_key.startswith(RUN_STATE_PREFIX)


def _is_run_lock_and_state_key(remote_key: ObjectKey) -> bool:
    return remote_key.startswith(RUN_LOCK_AND_STATE_PREFIX)


def _stated_digest(landed: ObjectInfo, key: ObjectKey) -> Sha256Hex:
    if landed.sha256 is None:  # pragma: no cover - both adapters hash what they wrote
        raise BlobIntegrityError(key)
    return landed.sha256


class _readable_source:
    """The file to upload for one local key: the store's own file, or a staged copy of it.

    An async context manager rather than a function because the staged case has to clean up. The
    filesystem store answers `path_for`, so the common case stages nothing and a 40-megabyte camp
    file is read once; a store that cannot name a file for a key is copied out through
    :meth:`~debate_core.application.ports.evidence_store.EvidenceObjectStore.get_file` first, which
    keeps this module working against any implementation of the port rather than only that one.
    """

    def __init__(self, keyspace: SyncKeyspace, local_key: ObjectKey) -> None:
        self._keyspace = keyspace
        self._local_key = local_key
        self._staged: Path | None = None

    async def __aenter__(self) -> Path:
        direct = self._keyspace.local_path_for
        if direct is not None:
            return direct(self._local_key)
        directory = Path(tempfile.mkdtemp(prefix="debate-sync-"))
        self._staged = directory / "object"
        await self._keyspace.local.get_file(self._local_key, self._staged)
        return self._staged

    async def __aexit__(self, *_: object) -> None:
        if self._staged is not None:
            self._staged.unlink(missing_ok=True)
            self._staged.parent.rmdir()


class _staging_file:
    """A temporary path for a download that is verified before it is put into the local store."""

    def __init__(self, local_key: ObjectKey) -> None:
        self._local_key = local_key
        self._directory: Path | None = None

    def __enter__(self) -> Path:
        self._directory = Path(tempfile.mkdtemp(prefix="debate-sync-"))
        return self._directory / "object"

    def __exit__(self, *_: object) -> None:
        if self._directory is None:  # pragma: no cover - __enter__ always sets it
            return
        for leftover in self._directory.iterdir():
            leftover.unlink()
        self._directory.rmdir()
