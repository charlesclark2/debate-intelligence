"""ExportService.export_docx: cards and their failures in, the rendered .docx out (`v1-e06-t04`).

The card is t02's VERIFIED news-article card from `tests/fixtures/card/card_world.py`. The renderer is
the real one, handed to the service as its port the way a composition root would. The expected cite is
t01's hand-written expected cite for the page (`tests/fixtures/citation/news-article.expected.json`),
and the expected banner codes are written here from the failures each test hands in.

A card that names a format profile other than the one the document is rendered in is refused, every
such card listed, before anything is read or rendered (`v1-e06-t11`); a card that names it renders as
it did before that check.
"""

from __future__ import annotations

import hashlib
import io
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Final, cast

import docx
import pytest
from tests.fixtures.card.card_world import CardWorld, news_request, passages_left_apart
from tests.fixtures.verification.verification_world import run

from debate_core.application.card_types import CardFailure, CardFailureReason
from debate_core.application.export_service import ExportRefused, ExportService, FormatProfileMismatch
from debate_core.application.ports.persistence import ArticleRepository
from debate_core.domain import Card, VerificationStatus
from debate_core.evidence.card_rendering import CardToRender, DocumentHeadings
from debate_core.evidence.docx_manifest_part import read_embedded_manifest
from debate_core.evidence.docx_renderer import render_cards_docx
from debate_core.evidence.format_profile import (
    FORMAT_PROFILES_DIRECTORY,
    ResolvedFormatProfile,
    load_format_profile,
)
from debate_core.evidence.manifest import CardManifest
from debate_core.evidence.verification_types import ReasonCode
from debate_core.testing.fakes.clock_and_ids import FixedClock

REPOSITORY: Final = Path(__file__).resolve().parents[4]
TEAM_DEFAULT: Final = load_format_profile("team-default", REPOSITORY / FORMAT_PROFILES_DIRECTORY)
GENERATED_AT: Final = datetime(2026, 10, 27, 9, 30, tzinfo=UTC)
NEWS_FULL_CITE: Final = (
    'Whitfield 26 [Dana Whitfield; "Scientists Say Mammoth Revival Is Years Away"; The Daily Meridian; '
    "September 14, 2026; https://www.dailymeridian.example/science/2026/09/14/mammoth-revival-years-away; "
    "accessed October 26, 2026]"
)


class RecordingRenderer:
    """The real renderer, keeping what the service handed it."""

    def __init__(self) -> None:
        self.calls: list[tuple[CardManifest, tuple[CardToRender, ...], DocumentHeadings | None]] = []

    def __call__(
        self,
        manifest: CardManifest,
        cards: Sequence[CardToRender],
        profile: ResolvedFormatProfile,
        *,
        headings: DocumentHeadings | None = None,
        unverified_from: int | None = None,
    ) -> bytes:
        assert unverified_from is None, "export_docx never writes an UNVERIFIED section"
        self.calls.append((manifest, tuple(cards), headings))
        return render_cards_docx(manifest, cards, profile, headings=headings)


class DocxWorld:
    def __init__(self) -> None:
        self.cards = CardWorld()
        self.renderer = RecordingRenderer()
        self.export = ExportService(
            articles=self.cards.articles, clock=FixedClock(GENERATED_AT), render_docx=self.renderer
        )

    def cut(self) -> Card:
        snapshot_id = run(self.cards.add_page()).snapshot.snapshot_id
        return run(self.cards.card_service.cut_card(news_request(snapshot_id))).card


@pytest.fixture
def world() -> DocxWorld:
    return DocxWorld()


def paragraph_texts(data: bytes) -> list[str]:
    return [paragraph.text for paragraph in docx.Document(io.BytesIO(data)).paragraphs]


def test_export_docx_renders_the_cards_with_their_formatted_cite_and_embeds_their_manifest(
    world: DocxWorld, tmp_path: Path
) -> None:
    card = world.cut()

    data = run(world.export.export_docx([card], profile=TEAM_DEFAULT))

    path = tmp_path / "evidence.docx"
    path.write_bytes(data)
    assert read_embedded_manifest(path) == run(world.export.manifest([card]))
    assert paragraph_texts(data)[:2] == [card.tag, NEWS_FULL_CITE]
    [(_, [item], _)] = world.renderer.calls
    assert (item.cite.short_cite, item.cite.full_cite, item.unverified_reasons) == (
        "Whitfield 26",
        NEWS_FULL_CITE,
        (),
    )


def test_export_docx_names_each_failure_and_verifier_code_in_the_banner(world: DocxWorld) -> None:
    card = world.cut().evolve(verification_status=VerificationStatus.UNVERIFIED)
    failures = {
        card.card_id: [
            CardFailure(
                CardFailureReason.CITATION_UNVERIFIED,
                "published_at is not verified",
                fields=("published_at",),
            ),
            CardFailure(
                CardFailureReason.EVIDENCE_UNVERIFIED,
                "the verifier found a mismatch",
                verifier_code=ReasonCode.TEXT_MISMATCH,
            ),
            CardFailure(
                CardFailureReason.SPAN_MISMATCH,
                "the verifier found a mismatch",
                verifier_code=ReasonCode.TEXT_MISMATCH,
            ),
        ]
    }

    data = run(world.export.export_docx([card], profile=TEAM_DEFAULT, failures=failures))

    assert paragraph_texts(data)[1] == (
        "UNVERIFIED — not a finished card: "
        "CITATION_UNVERIFIED, EVIDENCE_UNVERIFIED, TEXT_MISMATCH, SPAN_MISMATCH"
    )


def test_export_docx_passes_the_headings_through(world: DocxWorld) -> None:
    card = world.cut()
    headings = DocumentHeadings(block="De-extinction DA")

    data = run(world.export.export_docx([card], profile=TEAM_DEFAULT, headings=headings))

    assert paragraph_texts(data)[0] == "De-extinction DA"
    assert world.renderer.calls[0][2] == headings


def test_export_docx_refuses_an_unverified_card_given_no_failure_to_name(world: DocxWorld) -> None:
    card = world.cut().evolve(verification_status=VerificationStatus.UNVERIFIED)

    with pytest.raises(ExportRefused, match="its banner must name why"):
        run(world.export.export_docx([card], profile=TEAM_DEFAULT))
    assert world.renderer.calls == []


def test_export_docx_refuses_failures_for_a_card_it_is_not_exporting(world: DocxWorld) -> None:
    card = world.cut()
    stray = CardFailure(CardFailureReason.SPAN_MISMATCH, "elsewhere")

    with pytest.raises(ExportRefused, match="0CARD000000000000000000009"):
        run(
            world.export.export_docx(
                [card], profile=TEAM_DEFAULT, failures={"0CARD000000000000000000009": [stray]}
            )
        )


def test_export_docx_needs_a_renderer(world: DocxWorld) -> None:
    export = ExportService(articles=world.cards.articles, clock=FixedClock(GENERATED_AT))

    with pytest.raises(ExportRefused, match="no DOCX renderer"):
        run(export.export_docx([world.cut()], profile=TEAM_DEFAULT))


# --------------------------------------------------------------------------------------------
# A card that names another format profile (v1-e06-t11)
# --------------------------------------------------------------------------------------------

PROFILES_DIRECTORY: Final = REPOSITORY / FORMAT_PROFILES_DIRECTORY
FLOW: Final = load_format_profile("flow", PROFILES_DIRECTORY)


class ReadsNoSnapshot:
    """An article repository the export must not reach: any read fails the test."""

    def __getattr__(self, name: str) -> object:
        raise AssertionError(f"the export read the article repository ({name}) before refusing")


def card_with_id(card: Card, number: int, format_profile: str) -> Card:
    return card.evolve(card_id=f"0CARD{number:021d}", format_profile=format_profile)


@pytest.mark.parametrize(
    ("named", "rendering"),
    [
        pytest.param("team-default", FLOW, id="another shipped profile"),
        pytest.param("Flow", FLOW, id="the same name in another case"),
        pytest.param("flow", TEAM_DEFAULT, id="the other way round"),
    ],
)
def test_export_docx_refuses_a_card_whose_format_profile_is_not_the_rendering_profile(
    world: DocxWorld, named: str, rendering: ResolvedFormatProfile
) -> None:
    card = world.cut().evolve(format_profile=named)

    with pytest.raises(FormatProfileMismatch) as refused:
        run(world.export.export_docx([card], profile=rendering))

    assert isinstance(refused.value, ExportRefused)
    assert (refused.value.rendering_profile, refused.value.cards) == (
        rendering.name,
        ((card.card_id, named),),
    )
    message = str(refused.value)
    assert f"card {card.card_id} names format profile {named!r}" in message
    assert f"rendered in {rendering.name!r}" in message
    assert world.renderer.calls == []


def test_export_docx_lists_every_mismatched_card_not_only_the_first(world: DocxWorld) -> None:
    cut = world.cut()
    cards = [
        card_with_id(cut, 1, "flow"),
        card_with_id(cut, 2, "team-default"),
        card_with_id(cut, 3, "flow"),
        card_with_id(cut, 4, "plain"),
    ]

    with pytest.raises(FormatProfileMismatch) as refused:
        run(world.export.export_docx(cards, profile=FLOW))

    assert refused.value.cards == (
        ("0CARD000000000000000000002", "team-default"),
        ("0CARD000000000000000000004", "plain"),
    )
    message = str(refused.value)
    assert "card 0CARD000000000000000000002 names format profile 'team-default'" in message
    assert "card 0CARD000000000000000000004 names format profile 'plain'" in message
    assert "0CARD000000000000000000001" not in message
    assert world.renderer.calls == []


def test_export_docx_refuses_a_mismatched_card_before_reading_any_snapshot(world: DocxWorld) -> None:
    renderer = RecordingRenderer()
    export = ExportService(
        articles=cast("ArticleRepository", ReadsNoSnapshot()),
        clock=FixedClock(GENERATED_AT),
        render_docx=renderer,
    )
    card = world.cut()

    with pytest.raises(FormatProfileMismatch):
        run(export.export_docx([card], profile=FLOW))
    assert renderer.calls == []


TODAYS_MATCHING_EXPORT_SHA256: Final = {
    "team-default": "cd3f6b9cccdcf93511b2bfbe29761754c86461b3cf037a9d71b189b6312e2959",
    "flow": "48eca65c14441437a819d943020628d5f68ef1500c3b734dfca8ef50c0694f3a",
    "plain": "a6a1c891609666e98d6797dec84d04b609533ad8c00bcbdfe8c71d98e79a81c9",
}
"""SHA-256 of `export_docx`'s bytes for the news card, its span ids fixed, named in and rendered in each
shipped profile. Measured in v1-e06-t11 on the service as it was before the profile check (commit
bb6059a), twice with the same result, and committed before the check was written. The zip entries' times
are the fixed clock's, so the bytes carry no wall-clock time. The card is cut as it was then, two passages
left apart (v1-e09-t43 joins them).

Measured again in v1-e09-t55, when card.markup 2.0.0 was pinned. That day the same export of a 1.1.0 card
still gave the earlier digests. A 2.0.0 card's document has the same text: its underlining takes in the
punctuation of its last words, and its manifest says 2.0.0 and the two later offsets."""


def with_fixed_span_ids(card: Card) -> Card:
    """``card`` with span ids that are the same every run: a span's id is otherwise a fresh ULID."""
    return card.evolve(
        spans=tuple(
            span.model_copy(update={"span_id": f"0SPAN{index + 1:021d}"})
            for index, span in enumerate(card.spans)
        )
    )


@pytest.mark.parametrize("profile_name", sorted(TODAYS_MATCHING_EXPORT_SHA256))
def test_export_docx_of_a_card_in_the_rendering_profile_writes_todays_bytes(
    world: DocxWorld, profile_name: str
) -> None:
    profile = load_format_profile(profile_name, PROFILES_DIRECTORY)
    with passages_left_apart():
        card = with_fixed_span_ids(world.cut()).evolve(format_profile=profile_name)

    data = run(world.export.export_docx([card], profile=profile))

    assert hashlib.sha256(data).hexdigest() == TODAYS_MATCHING_EXPORT_SHA256[profile_name]
