"""A markup answer's underline share, and the band outside which `card.markup` is asked again (v1-e09-t13).

The share is the selection's words that are underlined, over the selection's words. A word is a maximal
run of characters that are not whitespace, inside one passage (a passage's edge ends a word), and it
counts as underlined when at least half its characters are, v1-e09-t15's word rule. The band is the
PM's ruling Q1 of 2026-12-15: 25% to 60%, both edges inside.

Every offset and expected share below is counted by hand from the invented paragraphs
(`docs/process/working-agreements.md` §6).
"""

from __future__ import annotations

from typing import Any, Final

import pytest

from debate_core.domain import SpanStyle
from debate_core.evidence.normalization import NORMALIZER_VERSION, normalize
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection, MarkupSuggestion
from debate_core.evidence.snapshot_text import SnapshotText
from debate_core.evidence.underline_share import (
    UNDERLINE_SHARE_HIGH,
    UNDERLINE_SHARE_LOW,
    card_underlines_every_word,
    distance_from_band,
    underline_share,
    underlines_every_word,
)
from debate_core.testing.builders import build_card, build_card_span

# P1, 38 characters, 8 words:
#   "Dry"0-3 "oak"4-7 "holds"8-13 "its"14-17 "shape"18-23 "for"24-27 "ten"28-31 "years."32-38
P1: Final = "Dry oak holds its shape for ten years."
# P2, 21 characters, 4 words: "Kilns"0-5 "cut"6-9 "every"10-15 "loss."16-21
P2: Final = "Kilns cut every loss."
SOURCE: Final = "\n\n".join((P1, P2))


@pytest.fixture(scope="module")
def numbered() -> NumberedSnapshot:
    return NumberedSnapshot(SnapshotText.from_normalized(normalize(SOURCE, NORMALIZER_VERSION)))


def _selection(*passages: tuple[int, int, int, int | None]) -> CardSelection:
    return CardSelection.model_validate(
        {
            "passages": [
                {"first_paragraph": first, "last_paragraph": last, "start_offset": start, "end_offset": end}
                for first, start, last, end in passages
            ],
            "tag": {
                "text": "Dried oak lasts",
                "argument_role": "link",
                "need_alignment": "direct",
                "confidence": 0.5,
            },
            "rationale": "The paragraphs carry the claim.",
            "confidence": 0.5,
        }
    )


def _markup(*spans: tuple[int, int, int, str]) -> MarkupSuggestion:
    answer: dict[str, Any] = {
        "spans": [
            {"paragraph": p, "start_offset": s, "end_offset": e, "style": style, "purpose": None}
            for p, s, e, style in spans
        ],
        "rationale": "The marks keep the claim.",
    }
    return MarkupSuggestion.model_validate(answer)


BOTH_WHOLE: Final = _selection((1, 0, 2, None))
"""Both paragraphs whole: 12 words."""


def test_the_band_is_the_pm_s_25_to_60_percent() -> None:
    assert (UNDERLINE_SHARE_LOW, UNDERLINE_SHARE_HIGH) == (0.25, 0.60)


def test_underlined_words_over_the_selection_s_words(numbered: NumberedSnapshot) -> None:
    """ "Dry oak holds" (P1 0-13) and "Kilns cut" (P2 0-9): 5 of the 12 words."""
    markup = _markup((1, 0, 13, "underline"), (2, 0, 9, "underline"))

    assert underline_share(markup, BOTH_WHOLE, numbered) == pytest.approx(5 / 12)


def test_highlights_do_not_count_toward_the_underline_share(numbered: NumberedSnapshot) -> None:
    """ "Dry oak" underlined (P1 0-7), "holds its shape" only highlighted (8-23): 2 of 12."""
    markup = _markup((1, 0, 7, "underline"), (1, 8, 23, "highlight"))

    assert underline_share(markup, BOTH_WHOLE, numbered) == pytest.approx(2 / 12)


def test_a_word_counts_when_at_least_half_its_characters_are_underlined(numbered: NumberedSnapshot) -> None:
    """ "shape"18-23: 18-21 is 3 of 5 (in); "holds"8-13: 8-10 is 2 of 5 (out); "Kilns"0-5 with 0-3,
    3 of 5 (in); "loss."16-21 with 16-19 is 3 of 5 (in); "cut"6-9 with 6-7 is 1 of 3 (out). Half
    exactly is in: "years."32-38 with 32-35 is 3 of 6. So 4 of 12."""
    markup = _markup(
        (1, 18, 21, "underline"),
        (1, 8, 10, "underline"),
        (1, 32, 35, "underline"),
        (2, 0, 3, "underline"),
        (2, 6, 7, "underline"),
        (2, 16, 19, "underline"),
    )

    assert underline_share(markup, BOTH_WHOLE, numbered) == pytest.approx(4 / 12)


def test_only_the_selection_s_words_are_counted(numbered: NumberedSnapshot) -> None:
    """The selection is P1 4-23, "oak holds its shape": 4 words. "holds its" (8-17) is 2 of them; the
    underline outside the selection cannot happen in a guarded answer and is not asked about."""
    selection = _selection((1, 4, 1, 23))
    markup = _markup((1, 8, 17, "underline"))

    assert underline_share(markup, selection, numbered) == pytest.approx(2 / 4)


def test_a_passage_edge_ends_a_word(numbered: NumberedSnapshot) -> None:
    """Two passages, P1 0-5 ("Dry o", words "Dry" and "o") and P2 0-9 ("Kilns cut"): 4 words. The "o"
    underlined (4-5) is the whole of that word, so 1 of 4; were "oak" (4-7) the word, 1 of its 3
    characters would not count, and the share would be 0."""
    selection = _selection((1, 0, 1, 5), (2, 0, 2, 9))

    assert underline_share(_markup((1, 4, 5, "underline")), selection, numbered) == pytest.approx(1 / 4)
    assert underline_share(_markup((1, 0, 5, "underline")), selection, numbered) == pytest.approx(2 / 4)


def test_spans_that_overlap_are_counted_once(numbered: NumberedSnapshot) -> None:
    """Underlines P1 0-13 and 4-23 cover "Dry oak holds its shape": 5 of 12, not more."""
    markup = _markup((1, 0, 13, "underline"), (1, 4, 23, "underline"))

    assert underline_share(markup, BOTH_WHOLE, numbered) == pytest.approx(5 / 12)


def test_a_selection_with_no_words_has_no_share(numbered: NumberedSnapshot) -> None:
    """P1 3-4 is the one space between "Dry" and "oak"."""
    selection = _selection((1, 3, 1, 4))

    assert underline_share(_markup((1, 3, 4, "underline")), selection, numbered) is None


@pytest.mark.parametrize(
    ("share", "distance"),
    [
        (0.25, 0.0),
        (0.60, 0.0),
        (0.40, 0.0),
        (0.15, 0.10),
        (0.0, 0.25),
        (0.70, 0.10),
        (1.0, 0.40),
    ],
)
def test_the_distance_from_the_band_is_zero_inside_it_edges_included(share: float, distance: float) -> None:
    assert distance_from_band(share) == pytest.approx(distance)


# --------------------------------------------------------------------------------------------
# Every word underlined (v1-e09-t58): every letter and digit of the cut, and nothing less
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("spans", "every_word"),
    [
        pytest.param([(1, 0, 38), (2, 0, 21)], True, id="all-of-both-paragraphs"),
        pytest.param([(1, 0, 19), (1, 17, 38), (2, 0, 21)], True, id="spans-that-overlap"),
        pytest.param([(1, 0, 37), (2, 0, 20)], True, id="only-the-full-stops-left"),
        pytest.param([(1, 0, 23), (1, 24, 38), (2, 0, 21)], True, id="only-a-space-left"),
        pytest.param([(1, 0, 38), (2, 0, 15)], False, id="one-word-left"),
        pytest.param([(1, 0, 38), (2, 1, 21)], False, id="one-letter-left"),
        pytest.param([(1, 0, 38)], False, id="one-paragraph-left"),
    ],
)
def test_every_word_is_underlined_only_when_no_letter_is_left(
    numbered: NumberedSnapshot, spans: list[tuple[int, int, int]], every_word: bool
) -> None:
    markup = _markup(*[(paragraph, start, end, "underline") for paragraph, start, end in spans])

    assert underlines_every_word(markup, BOTH_WHOLE, numbered) is every_word


def test_a_highlight_underlines_nothing(numbered: NumberedSnapshot) -> None:
    markup = _markup((1, 0, 38, "underline"), (2, 0, 21, "highlight"))

    assert underlines_every_word(markup, BOTH_WHOLE, numbered) is False


def test_only_the_cut_s_own_words_are_asked_for(numbered: NumberedSnapshot) -> None:
    """The cut is P1 4-23, "oak holds its shape"; a cut with no word in it has none underlined."""
    markup = _markup((1, 4, 23, "underline"))

    assert underlines_every_word(markup, _selection((1, 4, 1, 23)), numbered) is True
    assert underlines_every_word(markup, _selection((1, 7, 1, 8)), numbered) is False


@pytest.mark.parametrize(
    ("spans", "every_word"),
    [
        pytest.param([(0, 38, SpanStyle.UNDERLINE)], True, id="all-of-it"),
        pytest.param([(0, 18, SpanStyle.UNDERLINE), (18, 37, SpanStyle.UNDERLINE)], True, id="but-its-stop"),
        pytest.param([(1, 38, SpanStyle.UNDERLINE)], False, id="one-letter-left"),
        pytest.param(
            [(0, 31, SpanStyle.UNDERLINE), (32, 38, SpanStyle.HIGHLIGHT)], False, id="a-word-only-highlighted"
        ),
        pytest.param([], False, id="nothing-marked"),
    ],
)
def test_a_finished_card_is_judged_by_its_own_marks(
    spans: list[tuple[int, int, SpanStyle]], every_word: bool
) -> None:
    card = build_card(
        evidence_text=P1,
        evidence_end_offset=len(P1),
        spans=tuple(
            build_card_span(
                span_id=f"01J{number:023}", start_offset=start, end_offset=end, style=style, purpose=None
            )
            for number, (start, end, style) in enumerate(spans)
        ),
    )

    assert card_underlines_every_word(card) is every_word
