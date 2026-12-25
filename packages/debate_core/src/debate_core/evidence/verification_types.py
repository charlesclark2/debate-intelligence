"""What verifying a card produces: a status, the reasons it is not VERIFIED, and the checks that ran.

A :class:`VerificationResult` is the evidence verifier's verdict on one card
(:class:`~debate_core.application.evidence_verifier.EvidenceVerifier`, architecture proposal §8 steps
5-6). It is VERIFIED only with no reasons and with every check in :data:`REQUIRED_CHECKS` recorded
as run, and UNVERIFIED only with at least one reason. Both rules are enforced at construction, so a
result cannot say VERIFIED while carrying a failure, and cannot say VERIFIED after a check was
skipped.

## Reason codes

Machine-readable, stable, one per kind of failure. A result carries every reason found, not only
the first, so one run reports everything wrong with a card:

* ``SNAPSHOT_MISSING``: the card names no snapshot, or its record or a blob is gone.
* ``HASH_MISMATCH``: a stored blob failed its integrity check, or the card's recorded text hash or
  normalizer version is not the snapshot's.
* ``UNKNOWN_NORMALIZER_VERSION``: the card or the snapshot names a normalizer version this code
  does not have.
* ``CARD_INCOMPLETE``: the card lacks something re-verification needs.
* ``TEXT_MISMATCH``: the card's evidence text is not the snapshot's text at its offsets.
* ``SPAN_OUT_OF_RANGE``: the offsets, or a span, do not fit the snapshot's evidence.
* ``CITATION_UNVERIFIED``: a required citation field is not marked verified.
* ``ARTICLE_MISMATCH``: the card cites a different article from the one its snapshot was taken of.
* ``PROVENANCE_MISMATCH``: the card's ``provenance_mode`` is not its snapshot's.
* ``CARD_INVALID``: a card read from a manifest is not a valid ``Card``, so it was never verified.
  Reported by the manifest reader, not by the verifier.
* ``SNAPSHOT_REFERENCE_MISMATCH``: the manifest's reference to the card's snapshot is not the stored
  snapshot record. Reported by the manifest reader (`v1-e06-t07`).
* ``MANUAL_EDIT`` and ``BODY_CARD_MISSING``: in a .docx, the body's evidence was changed in a way the
  edit policy does not allow, or the body holds no card for a manifest card. Reported by the manifest
  reader from the document body (`v1-e06-t07`).
* ``BODY_CARD_NOT_IN_MANIFEST``: in a .docx, a card in the body that the manifest does not list, such
  as one pasted in by hand. It is reported on that body card, not on a manifest card (`v1-e06-t07`).
* ``HIDDEN_CUT``: in a .docx, the body takes out the omission marker at one of the card's cuts, so a
  reader cannot see that text was cut there. Reported by the manifest reader (`v1-e06-t17`).

A :class:`WarningCode` is not a reason: it is something a reader of the card should know that leaves
the card VERIFIED, such as a bracketed interpolation in a .docx body (``INTERPOLATION_PRESENT``) or a
deletion there that removed a negating word (``NEGATION_REMOVED``).

## What VERIFIED means, and what it does not

:data:`REQUIRED_CHECKS` is the whole of it. In particular the verifier does **not** re-run the
content extractor on the raw bytes: that extractor arrives with E04, and until then the chain from
card to source ends at the snapshot's stored normalized text, whose bytes and hash are checked on
every load. ``checks_run`` on every result says which checks ran, so a VERIFIED result never implies
a raw-bytes reproduction that did not happen. See `docs/evidence/snapshot-text-format.md`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Final

from debate_core.domain import VerificationStatus
from debate_core.evidence._runtime_checks import is_instance

__all__ = [
    "REQUIRED_CHECKS",
    "VERIFIER_VERSION",
    "ReasonCode",
    "UnverifiedEvidenceError",
    "VerificationCheck",
    "VerificationReason",
    "VerificationResult",
    "WarningCode",
]

VERIFIER_VERSION: Final = "evidence-verifier-v2"
"""Recorded on every result. A change to which checks run, or to what one of them accepts, is a new
version, so a stored result says which rules it was reached under.

* ``evidence-verifier-v1`` (`v1-e03-t04`): the checks up to ``ARTICLE_MATCHES_SNAPSHOT``.
* ``evidence-verifier-v2`` (`v1-e03-t07`): adds ``PROVENANCE_MATCHES_SNAPSHOT``. A card claiming a
  provenance its snapshot does not have was VERIFIED under v1 and is not under v2.
"""


class ReasonCode(StrEnum):
    """Why a card is UNVERIFIED. Values are stable: they are written into reports and JSON output."""

    SNAPSHOT_MISSING = "SNAPSHOT_MISSING"
    """The card names no snapshot, or the snapshot record or one of its blobs does not exist."""

    HASH_MISMATCH = "HASH_MISMATCH"
    """Stored content is not what its record says (any of `SnapshotService.load`'s integrity checks
    other than the normalizer version), or the card records a text hash or normalizer version other
    than its snapshot's, so its offsets point into different text."""

    UNKNOWN_NORMALIZER_VERSION = "UNKNOWN_NORMALIZER_VERSION"
    """The card or its snapshot names a normalizer version this installation does not have, so its
    offsets cannot be interpreted here. Distinct from ``HASH_MISMATCH`` because nothing is damaged:
    the fix is newer code, not a fresh retrieval."""

    CARD_INCOMPLETE = "CARD_INCOMPLETE"
    """The card lacks something re-verification needs: evidence text and its offsets, the normalized
    text hash, the normalizer version, or at least one span. The same list the domain requires
    before a card may claim VERIFIED, plus the text hash that binds the card to the exact text."""

    TEXT_MISMATCH = "TEXT_MISMATCH"
    """The card's evidence text is not, character for character, the snapshot's normalized text at
    the card's offsets. Carries the first differing offset."""

    SPAN_OUT_OF_RANGE = "SPAN_OUT_OF_RANGE"
    """The card's offsets do not select evidence from the snapshot's text (past its end, empty,
    reversed), or a span runs outside the reconstructed evidence."""

    CITATION_UNVERIFIED = "CITATION_UNVERIFIED"
    """A required citation field is not marked verified. The verifier reads the per-field flags the
    citation service sets; it does not look the metadata up again."""

    ARTICLE_MISMATCH = "ARTICLE_MISMATCH"
    """The card's ``article_id`` is not the article its snapshot was taken of: a quotation attributed
    to a source it did not come from. A provenance failure, not damage, so it is not
    ``HASH_MISMATCH``; the quotation may still be verbatim from the snapshot."""

    PROVENANCE_MISMATCH = "PROVENANCE_MISMATCH"
    """The card's ``provenance_mode`` is not its snapshot's. Provenance travels from the snapshot onto
    every card cut from it; a card saying ``PUBLISHER_RETRIEVED`` about text a user supplied makes the
    strongest claim the platform has about text the platform never retrieved. A provenance failure,
    like ``ARTICLE_MISMATCH``; the quotation may still be verbatim."""

    CARD_INVALID = "CARD_INVALID"
    """A card read from a manifest passes the manifest's JSON Schema but is not a valid ``Card``: it
    breaks a rule the domain enforces at construction and a schema cannot express, such as ADR-0018's
    length invariant or canonical omissions. Nothing was compared with a snapshot, because there is
    no card to compare. Reported by
    :class:`~debate_core.application.verify_manifest.VerifyManifest`, never by the verifier, which
    only ever receives valid cards; the detail names the rule and where it failed, never the text.

    Not ``CARD_INCOMPLETE``, which says something re-verification needs is missing: every field may be
    present here, and a reader sent looking for an absent one would look in the wrong place."""

    SNAPSHOT_REFERENCE_MISMATCH = "SNAPSHOT_REFERENCE_MISMATCH"
    """The manifest's reference to the card's snapshot (its ``sha256``, normalized text hash,
    normalizer and extractor versions, ``retrieved_at`` or ``canonical_url``) is not the stored
    snapshot record's, or a version-2 manifest lists no valid reference to it (`v1-e06-t07`, the PM's
    amendment of 2026-10-26). The card may still be verbatim from the stored snapshot; what is wrong is
    what the manifest says about where that snapshot came from. Reported by
    :class:`~debate_core.application.verify_manifest.VerifyManifest`, never by the verifier; the detail
    names the differing fields, not their values. Not ``HASH_MISMATCH``, which says stored content is
    damaged: here the store is intact and the manifest is not."""

    MANUAL_EDIT = "MANUAL_EDIT"
    """A .docx body changes the card's evidence in a way the edit policy does not allow: a changed,
    added or partly deleted word (:mod:`debate_core.evidence.docx_verify`, `v1-e06-t07`). Carries the
    ``evidence_text`` range it replaced and the body range that replaced it, never the words.
    Reported by :class:`~debate_core.application.verify_manifest.VerifyManifest`."""

    BODY_CARD_MISSING = "BODY_CARD_MISSING"
    """A .docx's manifest lists the card and its body holds no card for it: no tag paragraph where the
    card should be (`v1-e06-t07`). Nothing in the document shows the card's evidence, so nothing shown
    can be called verified. Reported by
    :class:`~debate_core.application.verify_manifest.VerifyManifest`."""

    BODY_CARD_NOT_IN_MANIFEST = "BODY_CARD_NOT_IN_MANIFEST"
    """A .docx's body holds a card its manifest does not list, such as one pasted in by hand
    (`v1-e06-t07`, the PM's ruling of 2026-11-02). Nothing about it can be checked against a snapshot,
    so it is UNVERIFIED, and a document holding it is not a verified document. Carried by the body
    card's own entry, never by a manifest card's verdict; the detail gives its position in the body.
    Reported by :class:`~debate_core.application.verify_manifest.VerifyManifest`."""

    HIDDEN_CUT = "HIDDEN_CUT"
    """A .docx body does not show one of the card's cuts: the omission marker where the card cut text is
    gone, wherever the cut joins its two sides (:class:`~debate_core.evidence.docx_verify.HiddenCut`,
    `v1-e06-t17`, the PM's ruling of 2026-11-14). Every word left may be the source's, but a reader
    cannot see that text was cut, so the card is not verified. Not ``MANUAL_EDIT``, which says a quoted
    word changed: here the fix is to put the marker back. Carries the cut's ``evidence_text`` offset and
    the body offset where the marker should be, as empty ranges, never the words. Reported by
    :class:`~debate_core.application.verify_manifest.VerifyManifest`."""


class WarningCode(StrEnum):
    """Something about a card a reader should know. Never a reason: it changes no status."""

    INTERPOLATION_PRESENT = "INTERPOLATION_PRESENT"
    """A .docx body shows a bracketed interpolation in the card's evidence: words that are the
    debater's, not the source's (`v1-e06-t07`). The edit policy allows them; the report says where each
    is read and how long it is, never its words."""

    NEGATION_REMOVED = "NEGATION_REMOVED"
    """A deletion in a .docx body took out a word that negates, by the edit policy's own test
    (:func:`~debate_core.evidence.negation.removes_negation`, `v1-e06-t10`). The words left are still the
    source's, so the card verifies, but a cut that removes "not" can reverse what it says. The report
    gives the deletion's range in ``evidence_text`` and in the snapshot, never the words."""

    TEXT_LEFT_OUT = "TEXT_LEFT_OUT"
    """The card leaves out text between its first and last words, by its own omissions or by text missing
    from the middle of a .docx body (`v1-e09-t43`). NSDA and WDCA rules do not allow that, marked or not, so
    the card cannot be read in a round as it stands, whatever its status. The report gives how many
    characters, never the words. Cards `cut` made before that task may have one."""


class VerificationCheck(StrEnum):
    """One check the verifier can run. A result lists those that ran, passed or not."""

    CARD_COMPLETE = "card_complete"
    """The card has evidence text, offsets, a normalized text hash, a normalizer version and spans."""

    NORMALIZER_VERSION_KNOWN = "normalizer_version_known"
    """The card's normalizer version is one this code has."""

    CITATION_VERIFIED = "citation_verified"
    """Every required citation field is marked verified."""

    SNAPSHOT_INTEGRITY = "snapshot_integrity"
    """The snapshot record was found and `SnapshotService.load` passed: raw bytes hash to the record's
    `sha256` and are `byte_size` long, the normalized blob hashes to its key and is canonical, and its
    text hashes to `normalized_text_hash` under the record's normalizer version."""

    ARTICLE_MATCHES_SNAPSHOT = "article_matches_snapshot"
    """The card's ``article_id`` is the snapshot's: the card cites the article it quotes."""

    PROVENANCE_MATCHES_SNAPSHOT = "provenance_matches_snapshot"
    """The card's ``provenance_mode`` is the snapshot's: the card says truly where its text came from."""

    CARD_MATCHES_SNAPSHOT = "card_matches_snapshot"
    """The card's recorded text hash and normalizer version are the snapshot's."""

    EVIDENCE_RECONSTRUCTED = "evidence_reconstructed"
    """The evidence was cut again from the snapshot's stored normalized text at the card's offsets."""

    EVIDENCE_TEXT_EXACT = "evidence_text_exact"
    """The card's evidence text was compared, exactly, with the reconstruction."""

    SPANS_INSIDE_EVIDENCE = "spans_inside_evidence"
    """Every span lies inside the reconstructed evidence."""


REQUIRED_CHECKS: Final = frozenset(VerificationCheck)
"""Every check. A VERIFIED result must record all of them as run."""


@dataclass(frozen=True, slots=True)
class VerificationReason:
    """One reason a card is UNVERIFIED.

    ``detail`` is for people and never quotes evidence text: it gives offsets, lengths, code points
    and record values. ``first_differing_offset`` is set for ``TEXT_MISMATCH`` and only for it.
    """

    code: ReasonCode
    detail: str
    first_differing_offset: int | None = None
    """For ``TEXT_MISMATCH``: the first index at which the card's ``evidence_text`` and the
    reconstruction differ, **in evidence-text coordinates** (an index into ``evidence_text``, not
    into the snapshot). When one text is a prefix of the other it is the shorter one's length. For a
    card quoting one contiguous range, the snapshot offset is ``evidence_start_offset`` plus this."""

    def __post_init__(self) -> None:
        if not is_instance(self.code, ReasonCode):
            raise TypeError(f"code must be a ReasonCode, got {self.code!r}")
        is_text_mismatch = self.code is ReasonCode.TEXT_MISMATCH
        if is_text_mismatch != (self.first_differing_offset is not None):
            raise ValueError("first_differing_offset is set for TEXT_MISMATCH and only for it")
        if self.first_differing_offset is not None and self.first_differing_offset < 0:
            raise ValueError("first_differing_offset cannot be negative")


@dataclass(frozen=True, slots=True)
class VerificationResult:
    """The verifier's verdict on one card, and how it was reached.

    Constructed only with a status its reasons and checks support: VERIFIED with no reasons and
    every :data:`REQUIRED_CHECKS` member in ``checks_run``, UNVERIFIED with at least one reason.
    """

    card_id: str
    status: VerificationStatus
    reasons: tuple[VerificationReason, ...]
    checks_run: frozenset[VerificationCheck]
    verified_at: datetime
    """When the verification ran (timezone-aware, from the verifier's clock)."""
    verifier_version: str
    normalizer_version: str | None
    """The normalizer version the card records, which its offsets were taken under."""
    snapshot_id: str | None
    """The snapshot the card names."""

    def __post_init__(self) -> None:
        if self.verified_at.tzinfo is None:
            raise ValueError("verified_at must be timezone-aware")
        if self.status is VerificationStatus.VERIFIED:
            if self.reasons:
                raise ValueError("a VERIFIED result cannot carry reasons")
            skipped = REQUIRED_CHECKS - self.checks_run
            if skipped:
                raise ValueError(
                    "a VERIFIED result must record every check as run; not run: " + ", ".join(sorted(skipped))
                )
        elif not self.reasons:
            raise ValueError("an UNVERIFIED result must say why")

    @property
    def is_verified(self) -> bool:
        """True when the card's evidence was reproduced exactly and every check passed."""
        return self.status is VerificationStatus.VERIFIED

    @property
    def reason_codes(self) -> tuple[ReasonCode, ...]:
        """The codes of :attr:`reasons`, in order, without repeats."""
        return tuple(dict.fromkeys(reason.code for reason in self.reasons))


class UnverifiedEvidenceError(Exception):
    """A card that is not VERIFIED was about to be presented or exported as finished evidence.

    The hard-failure rule (architecture proposal §8): an UNVERIFIED card may be shown as a draft
    with its reasons, but never as a finished card. Raised by
    :meth:`~debate_core.application.evidence_verifier.EvidenceVerifier.ensure_finished`.
    """

    def __init__(self, result: VerificationResult) -> None:
        self.result = result
        """The verification that failed, with its reasons."""
        codes = ", ".join(result.reason_codes) or result.status.value
        super().__init__(f"card {result.card_id} is not verified evidence: {codes}")
