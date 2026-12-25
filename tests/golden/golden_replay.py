"""Each golden case's card replayed through today's renderer, and checked against its labels.

`v1-e09-t02-docx-golden-tests` (the PM's ruling of 2026-12-02). CI has no snapshot, but it does not
need one to put a golden case through the renderer: `expected.docx` embeds the card manifest, which
holds the very card the renderer drew (evidence, envelope, omissions, spans, verdict). With
`expected.json`'s cite and the verdict's reason, that is everything `render_cards_docx` is given.

* :func:`replay` renders a case's recorded card again, in `team-default`, with no snapshot and no
  model call. Every golden render is UNVERIFIED for `CITATION_UNVERIFIED` (ruling 1A of 2026-11-16),
  so a manifest that says anything else is refused rather than rendered with a reason it never had.
* :func:`consistency_problems` checks the recorded card against `expected.json` and `case.json` in
  offsets, digests and ids only: the replay trusts the recording, and this is what ties the recording
  to the labels. It reads and prints no text.
* :func:`update_goldens` is `pytest tests/golden --update-goldens`: it rewrites every `expected.docx`
  whose replay differs, by replay, and refuses outright when `CI` is set (:func:`ci_refusal`).

What replay cannot see is anything upstream of the renderer: the evidence cut from the snapshot,
`place_evidence_on_card`, the verifier's verdict. That is the operator's
`scripts/label_golden_card.py --render-expected --check`, which renders from the snapshots and
compares through the same :mod:`tests.golden.docx_structure`.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import label_golden_card as label  # noqa: E402
from pydantic import TypeAdapter  # noqa: E402
from tests.golden.docx_structure import Difference, differences, extract  # noqa: E402

from debate_core.domain import NonEmptyText, VerificationStatus  # noqa: E402
from debate_core.evidence.card_rendering import CardToRender  # noqa: E402
from debate_core.evidence.docx_manifest_part import embedded_manifest_bytes  # noqa: E402
from debate_core.evidence.docx_renderer import render_cards_docx  # noqa: E402
from debate_core.evidence.format_profile import ResolvedFormatProfile, load_format_profile  # noqa: E402
from debate_core.evidence.manifest import CardManifest  # noqa: E402

__all__ = [
    "FIXTURES_DIR",
    "KRITIK_FIXTURES_DIR",
    "RENDER_REASONS",
    "ReplayRefused",
    "Rewrite",
    "ci_refusal",
    "consistency_problems",
    "golden_cases",
    "render_profile",
    "replay",
    "replay_differences",
    "update_goldens",
]

FIXTURES_DIR: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards"
KRITIK_FIXTURES_DIR: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards_kritik"
"""`v1-e09-t24`'s separate set: its renders are goldens too."""
EXPECTED_RENDER: Final = label.EXPECTED_RENDER_NAME
EXPECTED_CARD: Final = "expected.json"
CASE: Final = "case.json"

RENDER_REASONS: Final = ("CITATION_UNVERIFIED",)
"""Why every golden render is UNVERIFIED: the team's cite is typed by hand (ruling 1A of 2026-11-16)."""

#: The domain's tag type strips the edges of a tag; the team's tag is compared as the card holds it.
_TAG: Final = TypeAdapter(NonEmptyText)

#: The values of `CI` that still allow `--update-goldens`: unset, empty, or plainly false.
_NOT_CI: Final = frozenset({"", "0", "false", "no"})


class ReplayRefused(Exception):
    """A case's recorded card cannot be replayed as a golden render. Its message holds no text."""


def golden_cases(fixtures_dir: Path = FIXTURES_DIR) -> list[Path]:
    return sorted(path.parent for path in fixtures_dir.glob(f"*/{CASE}"))


def render_profile() -> ResolvedFormatProfile:
    return load_format_profile(label.RENDER_PROFILE, label.FORMAT_PROFILES_DIR)


def _manifest(document: bytes) -> CardManifest:
    return CardManifest.model_validate_json(embedded_manifest_bytes(document))


def replay(case_dir: Path, profile: ResolvedFormatProfile) -> bytes:
    """`case_dir`'s recorded card rendered again by today's renderer: no snapshot, no model."""
    manifest = _manifest((case_dir / EXPECTED_RENDER).read_bytes())
    if len(manifest.cards) != 1:
        raise ReplayRefused(f"{case_dir.name}: the manifest holds {len(manifest.cards)} cards, not 1")
    (card,) = manifest.cards
    if card.verification_status is not VerificationStatus.UNVERIFIED:
        raise ReplayRefused(
            f"{case_dir.name}: the manifest's card is {card.verification_status.value}; every golden render "
            "is UNVERIFIED (CITATION_UNVERIFIED)"
        )
    expected = json.loads((case_dir / EXPECTED_CARD).read_text(encoding="utf-8"))
    return render_cards_docx(
        manifest, [CardToRender(card, label.cite_text(expected), RENDER_REASONS)], profile
    )


def replay_differences(case_dir: Path, profile: ResolvedFormatProfile) -> tuple[bytes, list[Difference]]:
    """The replay of `case_dir`, and where its structure parts from the committed `expected.docx`."""
    rendered = replay(case_dir, profile)
    return rendered, differences(extract((case_dir / EXPECTED_RENDER).read_bytes()), extract(rendered))


# --------------------------------------------------------------------------------------------
# The recorded card against the labels: offsets, digests and ids only
# --------------------------------------------------------------------------------------------


def _snapshot_pieces(start: int, end: int, segments: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """`[start, end)` of the card's evidence as snapshot ranges, one per segment it touches."""
    pieces: list[tuple[int, int]] = []
    evidence_at = 0
    for segment_start, segment_end in segments:
        length = segment_end - segment_start
        low, high = max(start, evidence_at), min(end, evidence_at + length)
        if low < high:
            pieces.append((segment_start + low - evidence_at, segment_start + high - evidence_at))
        evidence_at += length
    return pieces


def consistency_problems(case_dir: Path) -> list[str]:
    """Where `expected.docx`'s recorded card disagrees with `expected.json` and `case.json`.

    Each problem names the case and gives offsets, counts or field names only.
    """
    case_id = case_dir.name
    case: dict[str, Any] = json.loads((case_dir / CASE).read_text(encoding="utf-8"))
    expected: dict[str, Any] = json.loads((case_dir / EXPECTED_CARD).read_text(encoding="utf-8"))
    manifest = _manifest((case_dir / EXPECTED_RENDER).read_bytes())
    problems: list[str] = []
    if len(manifest.cards) != 1:
        return [f"{case_id}: the manifest holds {len(manifest.cards)} cards, not 1"]
    (card,) = manifest.cards
    record = case["snapshot"]
    segments = [(int(start), int(end)) for start, end in expected["segments"]]

    def check(what: str, recorded: object, labelled: object) -> None:
        if recorded != labelled:
            problems.append(
                f"{case_id}: {what}: expected.json/case.json say {labelled}, the render records {recorded}"
            )

    check("card id", card.card_id, label.golden_id("card", case_id))
    check("snapshot id", card.snapshot_id, label.golden_id("snapshot", case_id))
    check("normalized text hash", card.normalized_text_hash, record["normalized_text_sha256"])
    check("normalizer version", card.normalizer_version, record["normalizer_version"])
    (reference,) = manifest.snapshots
    check("snapshot raw SHA-256", reference.sha256, record["raw_sha256"])
    check("format profile", card.format_profile, label.RENDER_PROFILE)
    if card.tag != _TAG.validate_python(expected["tag"]):
        problems.append(f"{case_id}: tag: the render's tag is not expected.json's")
    check(
        "envelope",
        [card.evidence_start_offset, card.evidence_end_offset],
        [segments[0][0], segments[-1][1]],
    )
    check(
        "omitted ranges",
        [[o.start_offset, o.end_offset] for o in card.omitted_ranges],
        [[left[1], right[0]] for left, right in zip(segments, segments[1:], strict=False)],
    )
    check("evidence length", len(card.evidence_text), sum(end - start for start, end in segments))
    recorded_spans = sorted(
        (start, end, span.style.value, None if span.purpose is None else span.purpose.value)
        for span in card.spans
        for start, end in _snapshot_pieces(span.start_offset, span.end_offset, segments)
    )
    labelled_spans = sorted((s["start"], s["end"], s["style"], s["purpose"]) for s in expected["spans"])
    for number, (recorded, labelled) in enumerate(zip(recorded_spans, labelled_spans, strict=False)):
        if recorded != labelled:
            problems.append(
                f"{case_id}: span {number}: expected.json says [{labelled[0]}, {labelled[1]}) {labelled[2]} "
                f"(purpose {labelled[3]}), the render records [{recorded[0]}, {recorded[1]}) {recorded[2]} "
                f"(purpose {recorded[3]})"
            )
            break
    if len(recorded_spans) != len(labelled_spans):
        problems.append(
            f"{case_id}: span count: expected.json has {len(labelled_spans)}, the render records "
            f"{len(recorded_spans)}"
        )
    return problems


# --------------------------------------------------------------------------------------------
# --update-goldens
# --------------------------------------------------------------------------------------------


def ci_refusal(environ: Mapping[str, str]) -> str | None:
    """Why `--update-goldens` may not run here, or None: goldens are never rewritten in CI."""
    value = environ.get("CI", "").strip().lower()
    if value in _NOT_CI:
        return None
    return (
        f"--update-goldens refuses to run with CI={environ['CI']!r}: golden files are rewritten on a "
        "machine, by a person, and the coach reviews every rewrite in the pull request"
    )


@dataclass(frozen=True)
class Rewrite:
    case_id: str
    found: list[Difference]


def update_goldens(fixtures_dir: Path, environ: Mapping[str, str]) -> list[Rewrite]:
    """Rewrite, by replay, every `expected.docx` under `fixtures_dir` whose replay differs.

    Refuses before reading anything when `CI` is set. A render whose structure already matches is
    left as it is, byte for byte.
    """
    refusal = ci_refusal(environ)
    if refusal is not None:
        raise ReplayRefused(refusal)
    profile = render_profile()
    rewrites: list[Rewrite] = []
    for case_dir in golden_cases(fixtures_dir):
        rendered, found = replay_differences(case_dir, profile)
        if found:
            (case_dir / EXPECTED_RENDER).write_bytes(rendered)
            rewrites.append(Rewrite(case_dir.name, found))
    return rewrites
