"""Where stretches end, and what finishing them adds, counted by hand on invented text (v1-e09-t18)."""

from __future__ import annotations

import pytest
from tests.evals.card_spans.sentence_ends import StretchEnds, finished, sentences_of, stretch_ends

from debate_core.evidence.normalization import NORMALIZER_VERSION, normalize
from debate_core.evidence.snapshot_text import SnapshotText

# "Tides rose twice."0-17 (words end at 5, 10, 17)
# "Crews rowed home, cold and late."18-50 (words end at 23, 29, 35, 40, 44, 50)
# break 50-52; "One two three ... sixteen words here."52-
LONG = "One two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen."
TEXT = f"Tides rose twice. Crews rowed home, cold and late.\n\n{LONG}"
SNAPSHOT = SnapshotText.from_normalized(normalize(TEXT, NORMALIZER_VERSION))
SENTENCES = ((0, 17), (18, 50), (52, 52 + len(LONG)))
FIFTEENTH = 52 + LONG.index(" sixteen")
FOURTEENTH = 52 + LONG.index(" fifteen")


def test_the_sentences_are_the_snapshot_s_by_the_prompt_s_rule() -> None:
    assert SNAPSHOT.text == TEXT
    assert sentences_of(SNAPSHOT) == SENTENCES


@pytest.mark.parametrize(
    ("underline", "expected"),
    [
        pytest.param([(0, 17)], StretchEnds(1, 0, 0, 0), id="a-whole-sentence"),
        pytest.param([(0, 16)], StretchEnds(1, 0, 0, 0), id="only-the-stop-is-left"),
        pytest.param([(0, 10)], StretchEnds(1, 1, 0, 0), id="a-word-is-left"),
        pytest.param([(6, 17)], StretchEnds(1, 0, 0, 0), id="a-late-start-is-not-an-end"),
        pytest.param([(0, 10), (11, 17)], StretchEnds(1, 0, 0, 0), id="joined-across-a-space"),
        pytest.param([(0, 5), (11, 17)], StretchEnds(2, 1, 0, 0), id="two-stretches"),
        pytest.param([(0, 29)], StretchEnds(1, 1, 0, 0), id="ends-in-the-second-sentence"),
        pytest.param([(52, FIFTEENTH)], StretchEnds(1, 1, 1, 1), id="fifteen-words-is-long"),
        pytest.param([(52, FOURTEENTH)], StretchEnds(1, 1, 0, 0), id="fourteen-is-not"),
        pytest.param([(52, 52 + len(LONG))], StretchEnds(1, 0, 1, 0), id="long-and-finished"),
        pytest.param([], StretchEnds(), id="no-underlining"),
    ],
)
def test_each_stretch_is_counted_by_its_end(underline: list[tuple[int, int]], expected: StretchEnds) -> None:
    assert stretch_ends(TEXT, SENTENCES, underline) == expected


def test_the_rates_are_shares_of_the_stretches_and_of_the_long_ones() -> None:
    total = StretchEnds(4, 3, 2, 1) + StretchEnds(1, 0, 0, 0)

    assert total == StretchEnds(5, 3, 2, 1)
    assert (total.rate, total.long_rate) == (0.6, 0.5)
    assert (StretchEnds().rate, StretchEnds().long_rate) == (None, None)


@pytest.mark.parametrize(
    ("underline", "passages", "expected"),
    [
        pytest.param([(0, 10)], [(0, 50)], ((0, 17),), id="runs-on-to-its-sentence-s-end"),
        pytest.param([(0, 17)], [(0, 50)], ((0, 17),), id="a-finished-one-stays"),
        pytest.param([(24, 29)], [(0, 35)], ((24, 35),), id="never-past-its-passage"),
        pytest.param([(0, 5), (18, 23)], [(0, 50)], ((0, 50),), id="stretches-that-meet-are-one"),
        pytest.param([(0, 5), (11, 13)], [(0, 50)], ((0, 17),), id="two-in-one-sentence"),
    ],
)
def test_finishing_runs_each_stretch_to_its_sentence_s_end(
    underline: list[tuple[int, int]], passages: list[tuple[int, int]], expected: tuple[tuple[int, int], ...]
) -> None:
    assert finished(TEXT, SENTENCES, underline, passages) == expected
