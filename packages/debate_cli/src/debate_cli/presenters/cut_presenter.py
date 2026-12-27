"""What `debate-research cut` says at each stage and about each outcome (`v1-e06-t06`).

Every decision was made in `debate_core` before anything here runs: whether the page could be read
(the access classifier), what the card is and whether it verifies (CardService), and what the
document holds (ExportService). This module only puts those answers into words and shapes:

* **Progress**, one line per stage on stderr, in order: `fetch`, `extract`, `select`, `verify`,
  `export`. For `--from-paste` the `fetch` line says the stored USER_SUPPLIED copy answered. Under
  `--json` each is an event object (:meth:`~debate_cli.output.CliOutput.event_line`), so stdout still
  carries one object. `select` is announced before the model is asked, because that is the stage a
  person waits on.
* **The payload**: the card's id and status (`status`, as `verify` names a card's), the file, the
  source with its provenance (USER_SUPPLIED for `--from-paste`) and snapshot, each failure reason,
  each model call's provenance, and the manifest's identity: its version, time, cards, snapshot
  references and the SHA-256 of the manifest bytes embedded in the document. Never evidence text or
  a model's words, as no `--json` payload carries them (:mod:`debate_cli.output`). The manifest itself,
  evidence included, is the one in the .docx.
* **A long cut** (`v1-e09-t43`): a card leaves nothing out between its first and last words, so what lay
  between the passages the model chose is in it. Past :data:`MANY_CHARACTERS_JOINED` characters of that,
  the table and the payload (`characters_joined`) say how many, for a person to choose a shorter cut.
* **An author with no credentials** (`v1-e09-t42`): when no page read for the cite states one, the table
  and the payload (`authors_without_credentials`) name the author, so a person knows whom to look up.
  Never in the cite or the document, where it could be read in a round.
* **More authors than credentials are looked for** (`v1-e09-t59`): with more than three, the table and the
  payload (`credentials_limit`) say how many there are, and that only the first three were looked for. It
  is information, not a warning: no exit code changes for it, and the cite and the document never hold it.
* **Text the card leaves out** (`v1-e09-t44`): when the article's page shows text between the card's first and
  last words that the card lacks, or nobody could tell, the table says so, and that the card must not be read
  in a round until someone has looked. The table shows the first few words, so a person can find the place;
  the payload (`passage_check`) has kinds and counts only. Never in the document. Nothing missing, no row.
* **Every word underlined** (`v1-e09-t58`): when the card kept underlines all of its words, the table and
  the payload (`every_word_underlined`) say so, because nobody can read that aloud as a card: a person has to
  choose. The card is delivered whole. Never in the document.
* **The failures**: a source that is not ACCESSIBLE (exit 3, the status with the canonical URL) and a
  card that is not VERIFIED (exit 4, each reason). Exit codes are :class:`~debate_cli.exit_codes.ExitCode`'s;
  a cut that could not run at all is an exception, which the root group maps (exit 1 or 3).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

from rich.markup import escape

from debate_cli.exit_codes import ExitCode
from debate_cli.output import CliOutput, CommandFailure, JsonValue, TableSpec
from debate_core.application.article_fetch import SOURCE_NOT_ACCESSIBLE_CODE, FetchReport, SnapshotSummary
from debate_core.application.card_types import CardFailure, CardFailureReason, CutResult
from debate_core.application.cite_choice import MAX_AUTHORS_WITH_QUALS
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.retrieval.passage_check import MissingText, PassageCheck, TextKind

__all__ = [
    "ACCESS_STATUS_WORDS",
    "CARD_UNVERIFIED_CODE",
    "FAILURE_REASON_WORDS",
    "MANY_CHARACTERS_JOINED",
    "STAGES",
    "CutProgress",
    "cut_payload",
    "not_accessible",
    "unverified",
    "verdict_table",
]

STAGES: Final = ("fetch", "extract", "select", "verify", "export")
"""The stages progress names, in the order they run."""

CARD_UNVERIFIED_CODE: Final = ExitCode.CARD_UNVERIFIED.name
"""The `error.code` of a card exported UNVERIFIED: the exit code's own name, as for every outcome code."""

ACCESS_STATUS_WORDS: Final[dict[AccessStatus, str]] = {
    AccessStatus.PAYWALLED: "a subscription, metering or registration wall stands in front of the text",
    AccessStatus.BLOCKED: "the site served a bot challenge or block page instead of the article",
    AccessStatus.ROBOTS_DISALLOWED: "the site's robots rules do not allow this URL to be fetched",
    AccessStatus.NOT_FOUND: "the URL does not resolve to a document",
    AccessStatus.UNSUPPORTED_TYPE: "the document is of a kind the extractor cannot read",
    AccessStatus.ERROR: "the retrieval failed for a transport or server reason",
    AccessStatus.UNKNOWN: "the source was never classified",
}
"""What each status that is not ACCESSIBLE means, for the person reading the panel."""

FAILURE_REASON_WORDS: Final[dict[CardFailureReason, str]] = {
    CardFailureReason.MODEL_OUTPUT_INVALID: "the model's answer was refused, after its one repair",
    CardFailureReason.SPAN_MISMATCH: "the passage the model named could not be cut from the stored text",
    CardFailureReason.CITATION_UNVERIFIED: "a required cite field is missing or unverified",
    CardFailureReason.EVIDENCE_UNVERIFIED: "the verifier did not pass the evidence against its snapshot",
}
"""What each reason a card is UNVERIFIED means, before its own detail."""

MANY_CHARACTERS_JOINED: Final = 3000
"""More characters than this between the passages the model chose, and `cut` says how many it kept, so a
person can choose a shorter cut (v1-e09-t43, the PM's ruling of 2026-12-23)."""

_NOT_IN_A_ROUND: Final = "Do not read this card in a round until you have checked it against the article."
_OPENING_WORDS: Final = 8
"""How many of a missing text's words the table shows, for a person to find its place on the page."""

_LABEL_WIDTH: Final = 8
"""Each progress line starts with its stage padded to this width, so the lines align."""


class CutProgress:
    """Writes one line per stage to stderr, as text for a person or as an event object under `--json`."""

    def __init__(self, output: CliOutput, command: str) -> None:
        self._output = output
        self._command = command

    def fetched(self, report: FetchReport) -> None:
        provenance = report.provenance_mode
        if provenance is ProvenanceMode.USER_SUPPLIED:
            text = (
                f"{provenance.value} {report.canonical_url} (your stored copy answered; nothing was fetched)"
            )
        else:
            how = "fetched from the publisher" if report.fetched else "a recent stored snapshot answered"
            text = f"{report.access_status.value} {report.canonical_url} ({how})"
        self._line(
            "fetch",
            text,
            canonical_url=report.canonical_url,
            access_status=report.access_status.value,
            provenance_mode=provenance.value if provenance is not None else None,
            fetched=report.fetched,
        )

    def extracted(self, snapshot: SnapshotSummary) -> None:
        self._line(
            "extract",
            f"{snapshot.paragraph_count} paragraphs, snapshot {snapshot.snapshot_id} "
            f"({snapshot.extractor_version})",
            snapshot_id=snapshot.snapshot_id,
            paragraph_count=snapshot.paragraph_count,
            extractor_version=snapshot.extractor_version,
            reused=snapshot.reused,
        )

    def selecting(self, prompts: Sequence[str]) -> None:
        self._line(
            "select",
            f"asking the model where the evidence is and what to underline ({', '.join(prompts)})",
            prompts=list(prompts),
        )

    def verified(self, result: CutResult) -> None:
        status = result.verification.status.value
        codes = [reason.value for reason in result.reason_codes]
        self._line(
            "verify",
            f"{status} card {result.card.card_id}" + (f": {', '.join(codes)}" if codes else ""),
            card_id=result.card.card_id,
            status=status,
            reasons=codes,
        )

    def exported(self, output: Path, profile: str) -> None:
        self._line("export", f"{output} ({profile})", output=str(output), format_profile=profile)

    def _line(self, stage: str, text: str, **data: JsonValue) -> None:
        self._output.event_line(self._command, stage, data, text=f"{stage:<{_LABEL_WIDTH}} {text}")


def cut_payload(
    report: FetchReport, result: CutResult, *, output: Path, profile: str, manifest_bytes: bytes
) -> dict[str, JsonValue]:
    """The cut as one JSON object: `data` on exit 0, `error.details` on exit 4. No evidence text."""
    manifest: dict[str, Any] = json.loads(manifest_bytes)
    snapshot = report.snapshot
    joined = _many_joined(result)
    unnamed = result.authors_without_credentials
    authors = result.authors_past_the_credentials_limit
    return {
        "card_id": result.card.card_id,
        "status": result.verification.status.value,
        "output": str(output),
        "format_profile": profile,
        "source": {
            "requested_url": report.requested_url,
            "canonical_url": report.canonical_url,
            "access_status": report.access_status.value,
            "provenance_mode": report.provenance_mode.value if report.provenance_mode is not None else None,
            "fetched": report.fetched,
            "snapshot_id": snapshot.snapshot_id if snapshot is not None else None,
            "snapshot_reused": snapshot.reused if snapshot is not None else None,
        },
        "reasons": [_reason(failure) for failure in result.reasons],
        "model_calls": [call.model_dump(mode="json") for call in result.metadata],
        "manifest": {
            "manifest_version": manifest["manifest_version"],
            "generated_at": manifest["generated_at"],
            "card_ids": [card["card_id"] for card in manifest["cards"]],
            "snapshots": manifest["snapshots"],
            "sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        },
        **({"characters_joined": joined} if joined else {}),
        **({"every_word_underlined": True} if result.every_word_underlined else {}),
        **({"authors_without_credentials": list(unnamed)} if unnamed else {}),
        **({"credentials_limit": {"authors": authors, "first": MAX_AUTHORS_WITH_QUALS}} if authors else {}),
        **({"passage_check": _counts(warning)} if (warning := _passage_warning(result)) else {}),
    }


def _passage_warning(result: CutResult) -> PassageCheck | None:
    """The passage check when it has something to say: text is missing, or it could not be told."""
    check = result.passage
    return check if check is not None and (check.missing or check.uncheckable is not None) else None


def _counts(check: PassageCheck) -> dict[str, JsonValue]:
    counts = check.counted()
    return {
        "missing": [
            {"kind": count.kind.value, "pieces": count.pieces, "characters": count.characters}
            for count in counts.missing
        ],
        "uncheckable": counts.uncheckable.value if counts.uncheckable is not None else None,
    }


def _passage_row(check: PassageCheck) -> tuple[str, str]:
    """What the card leaves out, or that nobody could tell, in words a coach reads."""
    if check.uncheckable is not None:
        return (
            "Not checked",
            f"This card could not be compared with its article: {check.uncheckable.in_words}. It may leave "
            f"out part of the article between its first and last words. {_NOT_IN_A_ROUND}",
        )
    counts = check.counted()
    pieces = sum(count.pieces for count in counts.missing)
    kinds = ", ".join(f"{count.kind.in_words}: {count.characters}" for count in counts.missing)
    unsure = all(count.kind is TextKind.UNCLEAR for count in counts.missing)
    return (
        "Left out",
        f"This card {'may leave' if unsure else 'leaves'} out part of the article between its first and last "
        f"words. The page has {pieces} {'piece' if pieces == 1 else 'pieces'} of text there that the card "
        f"lacks, {counts.characters} characters ({kinds}). The first starts "
        f"\u201c{escape(_first_words(check.missing[0]))}\u201d. {_NOT_IN_A_ROUND}",
    )


def _first_words(missing: MissingText) -> str:
    """A page's words, for :func:`rich.markup.escape`: a table reads "[on loan]" as a style."""
    words = "".join(sign if sign.isprintable() else " " for sign in missing.opening).split()
    whole = missing.characters <= len(missing.opening)
    # An opening shorter than its text may end inside a word.
    kept = words[:_OPENING_WORDS] if whole or len(words) == 1 else words[:-1][:_OPENING_WORDS]
    return " ".join(kept) + ("" if whole and len(kept) == len(words) else "\u2026")


def _no_credentials(authors: Sequence[str]) -> str:
    """The sentence that says no credential was found, naming each author."""
    return (
        f"none were found for {', '.join(authors)}: no page read for this cite states one. Look them up "
        "before you read the card."
    )


def _many_joined(result: CutResult) -> int:
    """How many characters joining the passages kept in the card, or 0 when that is not worth saying."""
    return result.characters_joined if result.characters_joined > MANY_CHARACTERS_JOINED else 0


def verdict_table(result: CutResult, payload: dict[str, JsonValue], report: FetchReport) -> TableSpec:
    """The card as a person reads it: where it went, what it was cut from, and how it was made."""
    manifest: Any = payload["manifest"]
    calls = ", ".join(
        f"{call.prompt_id}@{call.prompt_version} ({call.route.model_id})" for call in result.metadata
    )
    snapshot = report.snapshot
    rows = [
        ("Card", result.card.card_id),
        ("Status", result.verification.status.value),
        ("Written to", str(payload["output"])),
        ("Format profile", str(payload["format_profile"])),
        ("Source", report.canonical_url),
        ("Provenance", report.provenance_mode.value if report.provenance_mode is not None else "none"),
        ("Snapshot", snapshot.snapshot_id if snapshot is not None else "none"),
        ("Model calls", calls or "none"),
        ("Manifest", f"version {manifest['manifest_version']}, SHA-256 {manifest['sha256']}"),
    ]
    if joined := _many_joined(result):
        rows.append(
            (
                "Long cut",
                f"{joined} characters lie between the passages the model chose, and the card quotes them: a "
                "card may leave nothing out between its first and last words. For a shorter card, cut again "
                "with a narrower --need, or shorten this one from its start or its end.",
            )
        )
    if result.every_word_underlined:
        rows.append(
            (
                "Underlining",
                "Every word of this card is underlined, so nothing on it says what to read. Choose what you "
                "will read, and take the underline off the rest, before you use the card in a round.",
            )
        )
    if authors := result.authors_past_the_credentials_limit:
        rows.append(("Authors", f"{authors} authors. Credentials are looked for only for the first three."))
    if result.authors_without_credentials:
        rows.append(("Credentials", _no_credentials(result.authors_without_credentials)))
    if warning := _passage_warning(result):
        rows.append(_passage_row(warning))
    return TableSpec(
        title=f"{result.verification.status.value} card {result.card.card_id}",
        columns=("Field", "Value"),
        rows=rows,
    )


def not_accessible(report: FetchReport, output: Path) -> CommandFailure:
    """Exit 3: the source is not ACCESSIBLE, so no card was cut and nothing was written."""
    evidence = report.evidence
    marker = evidence.marker.marker_id if evidence is not None and evidence.marker is not None else None
    details: dict[str, JsonValue] = {
        "access_status": report.access_status.value,
        "canonical_url": report.canonical_url,
        "requested_url": report.requested_url,
        "reason": report.reason,
        "status_code": evidence.status_code if evidence is not None else None,
        "marker": marker,
        "rules_version": report.rules_version,
    }
    return CommandFailure(
        code=SOURCE_NOT_ACCESSIBLE_CODE,
        message=f"{report.access_status.value}: {ACCESS_STATUS_WORDS[report.access_status]}. {report.reason}",
        exit_code=ExitCode.RETRIEVAL_FAILURE,
        details=details,
        hint=f"No card was cut and nothing was written to {output}. Paywalls and robots rules are never "
        "worked around; cut from a source the platform may read.",
        panel_details={
            "access_status": report.access_status.value,
            "canonical_url": report.canonical_url,
            "status_code": details["status_code"],
            "marker": marker,
        },
    )


def unverified(result: CutResult, payload: dict[str, JsonValue]) -> CommandFailure:
    """Exit 4: the card was saved and written UNVERIFIED, with its banner; each reason is printed."""
    return CommandFailure(
        code=CARD_UNVERIFIED_CODE,
        message=f"card {result.card.card_id} is UNVERIFIED: written to {payload['output']} with its banner, "
        "and not finished evidence",
        exit_code=ExitCode.CARD_UNVERIFIED,
        details=payload,
        hint="An UNVERIFIED card must not be read as evidence. Each reason above says what failed.",
        panel_details=_reasons_panel(result.reasons),
    )


def _reasons_panel(reasons: Sequence[CardFailure]) -> dict[str, JsonValue]:
    """One line per reason, under its code and the verifier's; a code that repeats is numbered."""
    panel: dict[str, JsonValue] = {}
    for failure in reasons:
        label = _reason_label(failure)
        repeated = sum(1 for key in panel if key == label or key.startswith(f"{label} #"))
        panel[f"{label} #{repeated + 1}" if repeated else label] = _reason_sentence(failure)
    return panel


def _reason(failure: CardFailure) -> dict[str, JsonValue]:
    return {
        "reason": failure.reason.value,
        "detail": failure.detail,
        "fields": list(failure.fields),
        "verifier_code": failure.verifier_code.value if failure.verifier_code is not None else None,
    }


def _reason_label(failure: CardFailure) -> str:
    code = failure.reason.value
    return f"{code} ({failure.verifier_code.value})" if failure.verifier_code is not None else code


def _reason_sentence(failure: CardFailure) -> str:
    fields = f" [{', '.join(failure.fields)}]" if failure.fields else ""
    return f"{FAILURE_REASON_WORDS[failure.reason]}{fields}: {failure.detail}"
