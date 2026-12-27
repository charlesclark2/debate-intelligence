"""A cut card with every warning `cut` has, for the tests of the commands that cut several (`v1-e09-t57`).

The words and the JSON are written by hand, and compared with what a command prints and saves.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any, Final

import pytest

from debate_cli.presenters import card_notes
from debate_core.application.card_service import CardService
from debate_core.application.card_types import (
    CardFailure,
    CardFailureReason,
    CutRequest,
    CutResult,
    NeedShortfall,
)
from debate_core.domain import Card, ProvenanceMode, VerificationStatus
from debate_core.evidence.selection_contract import NeedAlignment
from debate_core.evidence.verification_types import ReasonCode, VerificationReason, VerificationResult
from debate_core.retrieval.passage_check import MissingText, PassageCheck, TextKind

MISSING_WORDS: Final = "Zanzibar shipping costs"
"""What the page shows and the card lacks, and part of the need: on the screen, in no file and no JSON."""
EVERY_WARNING: Final[dict[str, Any]] = {
    "need_shortfall": NeedShortfall(NeedAlignment.PARTIAL, f"a rise in\n{MISSING_WORDS}"),
    "characters_joined": 3200,
    "every_word_underlined": True,
    "authors_without_credentials": ("Dana Whitfield",),
    "passage": PassageCheck(missing=(MissingText(TextKind.HEADING, len(MISSING_WORDS), MISSING_WORDS),)),
}
EVERY_WARNING_FIELDS: Final[dict[str, Any]] = {
    "need_support": {"alignment": "partial"},
    "characters_joined": 3200,
    "every_word_underlined": True,
    "authors_without_credentials": ["Dana Whitfield"],
    "passage_check": {
        "missing": [{"kind": "HEADING", "pieces": 1, "characters": len(MISSING_WORDS)}],
        "uncheckable": None,
    },
}
"""Beside `card_words`, the number of words, which is each card's own."""
WARNING_LINES: Final = (
    "  Need: This card proves only part of what you asked for. You asked for: \u201ca rise in "
    f"{MISSING_WORDS}\u201d. The card's tag: \u201c",
    "  Long cut: This card is ",
    "  Underlining: Every word of this card is underlined, so nothing on it says what to read.",
    "  Credentials: none were found for Dana Whitfield: no page read for this cite states one.",
    "  Left out: This card leaves out part of the article between its first and last words.",
)
"""How each warning's line under the table starts, in order."""


def warn_about_every_card(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every card the commands cut from here on comes back as it was cut, with every warning beside it."""
    cut_card = CardService.cut_card

    async def with_every_warning(self: CardService, request: CutRequest) -> CutResult:
        return replace(await cut_card(self, request), **EVERY_WARNING)

    monkeypatch.setattr(CardService, "cut_card", with_every_warning)
    monkeypatch.setattr(card_notes, "LONG_CARD_WORDS", 3)


def warnings_under(stdout: str, rank: int, title: str) -> list[str]:
    """The lines a command printed for one card, or none when it printed no heading for it."""
    lines = stdout.splitlines()
    heading = f"Check card {rank}, \u201c{title}\u201d:"
    if heading not in lines:
        return []
    after = lines[lines.index(heading) + 1 :]
    return after[: next((at for at, line in enumerate(after) if not line.startswith("  ")), len(after))]


def assert_every_warning_is_under(stdout: str, rank: int, title: str) -> None:
    said = warnings_under(stdout, rank, title)
    assert len(said) == len(WARNING_LINES), stdout
    for line, start in zip(said, WARNING_LINES, strict=True):
        assert line.startswith(start)


def unverified_cut(body: str, **changes: Any) -> CutResult:
    """An UNVERIFIED cut whose card's body is `body`."""
    card = Card(
        owner_id="0STVDENT000000000000000001",
        article_id="0ART0000000000000000000001",
        snapshot_id="0SNAP000000000000000000001",
        tag="A tag",
        evidence_text=body,
        evidence_start_offset=0,
        evidence_end_offset=len(body),
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        verification_status=VerificationStatus.UNVERIFIED,
    )
    code = ReasonCode.CARD_INCOMPLETE
    verdict = VerificationResult(
        card_id=card.card_id,
        status=VerificationStatus.UNVERIFIED,
        reasons=(VerificationReason(code, "no cite"),),
        checks_run=frozenset(),
        verified_at=datetime(2026, 12, 26, tzinfo=UTC),
        verifier_version="1",
        normalizer_version=None,
        snapshot_id=card.snapshot_id,
    )
    failure = CardFailure(CardFailureReason.EVIDENCE_UNVERIFIED, "no cite", verifier_code=code)
    return CutResult(card=card, verification=verdict, metadata=(), reasons=(failure,), **changes)
