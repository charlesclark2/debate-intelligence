"""The vote of three saved answers, on made-up cards (v1-e09-t81). No golden card's text is read."""

from __future__ import annotations

import json
from dataclasses import astuple, replace
from pathlib import Path

import pytest
from tests.evals.card_spans import markup_vote
from tests.evals.card_spans.corpus import SetupError, read_corpus
from tests.evals.card_spans.invented_corpus import LD_CARD, build_invented_world
from tests.evals.card_spans.markup_vote import (
    Answer,
    CardAnswers,
    Scores,
    by_characters,
    by_sentences,
    judge,
    marked_by,
    of_single_answers,
    of_the_vote,
    print_count,
    same_cut,
    voted,
)

SENTENCES = tuple(frozenset(range(place * 10, place * 10 + 10)) for place in range(12))
"""Twelve sentences of ten characters. The cut holds the first ten."""


def sentences(*places: int) -> frozenset[int]:
    return frozenset[int]().union(*(SENTENCES[place] for place in places))


CUT = sentences(*range(10))
NO_CUT = Answer(frozenset(), frozenset())


def card(*marked: frozenset[int], case_id: str = "pf-900", event: str = "PF") -> CardAnswers:
    """A card whose coach underlines the first three sentences and one outside the cut."""
    answers = tuple(Answer(CUT, underline) for underline in marked)
    return CardAnswers(case_id, event, sentences(0, 1, 2, 10), SENTENCES, answers, markup_usd=0.06)


def test_a_sentence_is_underlined_when_enough_of_the_three_answers_mark_it() -> None:
    """Sentence 0 is marked by all three, 1 by two and 2 by one."""
    one = card(sentences(0, 1, 2), sentences(0, 1), sentences(0))

    assert voted(one) == sentences(0, 1)
    assert voted(one, least=1) == sentences(0, 1, 2)
    assert voted(one, least=3) == sentences(0)
    assert marked_by([one, one]) == {1: 2, 2: 2, 3: 2}


def test_a_marked_phrase_votes_for_its_sentence_which_is_underlined_whole_up_to_the_cut_s_edge() -> None:
    cut = CUT - {98, 99}
    phrases = (frozenset({3, 4}), frozenset({8}), frozenset({95}), frozenset({91}))
    marked = (phrases[0], phrases[1] | phrases[2], phrases[3])
    one = replace(card(), answers=tuple(Answer(cut, underline) for underline in marked))

    assert voted(one) == sentences(0) | (sentences(9) & cut)


def test_the_single_answers_are_scored_alone_and_then_averaged() -> None:
    """F1 is 0.667 for two of the coach's four sentences and no other, and 0 for a wrong one."""
    one = card(sentences(0, 1), sentences(0, 1), sentences(5))

    single, vote = of_single_answers(one), of_the_vote(one)

    assert astuple(single) == pytest.approx((2 / 3, 1 / 3, 4 / 9))
    assert astuple(vote) == pytest.approx((1.0, 0.5, 2 / 3))


def test_a_sentence_the_coach_underlined_in_part_is_the_coach_s_when_counted_in_sentences() -> None:
    one = replace(card(*[sentences(0)] * 3), coach=frozenset({0, 1, 2, 3, 4}))

    assert by_characters(one, voted(one)).precision == 0.5
    assert by_sentences(one, voted(one)) == Scores(1.0, 1.0, 1.0)


def test_a_refused_answer_marks_nothing_and_scores_0_and_both_others_must_agree() -> None:
    one = card(sentences(0, 1), sentences(0, 2), frozenset())

    assert same_cut(one)
    assert voted(one) == sentences(0)
    assert of_single_answers(one).precision == pytest.approx(2 / 3)


def test_a_card_whose_selection_was_refused_does_not_count() -> None:
    kept = Answer(CUT, sentences(0))

    assert not same_cut(replace(card(), answers=(kept, kept, NO_CUT)))
    assert not same_cut(replace(card(), answers=(NO_CUT, NO_CUT, NO_CUT)))


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        ({"best": (0.050, 0.0), "other": (0.030, 0.0), "ld": (0.010, 0.0)}, []),
        ({"best": (0.050, 0.0), "other": (0.027, 0.0), "ld": (0.010, 0.0)}, [1]),
        ({"best": (0.050, 0.0), "other": (0.040, -0.060), "ld": (0.0, 0.0)}, []),
        ({"best": (0.050, 0.0), "other": (0.040, -0.063), "ld": (0.0, 0.0)}, [2]),
        ({"best": (0.050, 0.0), "other": (0.050, 0.0), "ld": (-0.001, 0.0)}, [3]),
        ({"best": (0.300, 0.0), "other": (0.0, 0.0), "ld": (0.0, 0.0)}, [4]),
        ({"best": (0.0, 0.0), "other": (-0.1, -0.1), "ld": (-0.1, -0.1)}, [1, 2, 3, 4]),
    ],
)
def test_the_rule_at_its_limits(changes: dict[str, tuple[float, float]], failed: list[int]) -> None:
    """Each card's change in F1 and recall. The first case is on condition 1's limit, the third on 2's."""
    marks = (sentences(0, 5), sentences(0, 6), sentences(0, 7))
    cards = [card(*marks, case_id=name, event="LD" if name == "ld" else "PF") for name in changes]

    def scorer(one: CardAnswers, underline: frozenset[int]) -> Scores:
        f1, recall = changes[one.case_id] if underline == sentences(0) else (0.0, 0.0)
        return Scores(0.5, 0.5 + recall, 0.5 + f1)

    conditions = judge(cards, scorer)

    assert [one.number for one in conditions if not one.holds] == failed
    assert "`best`" in conditions[3].asks


def test_the_count_leaves_out_a_card_with_another_cut_and_calls_a_small_row_no_result(
    capsys: pytest.CaptureFixture[str],
) -> None:
    marks = (sentences(0, 5), sentences(0, 6), CUT)
    cards = [card(*marks, case_id=f"pf-9{place:02}") for place in range(13)]
    cards += [card(*marks, case_id=f"ld-9{place:02}", event="LD") for place in range(2)]
    shorter = Answer(sentences(0), sentences(0))
    other = replace(cards[0], case_id="pf-950", answers=(*cards[0].answers[:2], shorter))

    assert print_count([*cards, other]) == 0

    said = capsys.readouterr().out
    assert "15 of 16 cards hold the same cut" in said
    assert "* LD: 2 of 2\n* PF: 13 of 14\nLeft out: pf-950" in said
    assert "| LD (2, too few to be a result) | At least two of three |" in said
    assert "| All (15) | Mean of the single answers | 0.433 | 0.417 | 0.365 | 15 of 45 answers |" in said
    assert "| All (15) | At least one | 0.300 | 0.750 | 0.429 | 15 of 15 cuts |" in said
    assert "cost $0.0600 a card, one $0.0200" in said


def test_fewer_than_fifteen_cards_are_not_judged(capsys: pytest.CaptureFixture[str]) -> None:
    cards = [card(*[sentences(0)] * 3, case_id=f"ld-9{place:02}", event="LD") for place in range(14)]
    other = replace(cards[0], case_id="ld-950", answers=(*cards[0].answers[:2], NO_CUT))

    assert print_count([*cards, other]) == 3

    said = capsys.readouterr().out
    assert "STOP: fewer than 15 cards. 1 more hold the same cut in two samples" in said
    assert "Precision" not in said


def test_a_sample_that_does_not_reproduce_its_report_stops_the_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(markup_vote.harness, "main", lambda _: 2)

    assert markup_vote.main(["--saved", str(tmp_path), "--snapshots", str(tmp_path)]) == 2
    assert "sample 4 does not replay to its committed report (exit 2)" in capsys.readouterr().err


def test_a_card_is_read_from_a_replay_s_detail(tmp_path: Path) -> None:
    """The invented LD card, whose cut is one sentence, replayed by the harness itself."""
    world = build_invented_world(tmp_path, (LD_CARD,), {LD_CARD.case_id: "dev"})
    assert markup_vote.harness.main(world.cli_arguments()) == 0
    [detail] = world.detail.glob("*/detail.json")
    [row] = json.loads(detail.read_text(encoding="utf-8"))["cards"]
    [case] = read_corpus(world.fixtures)

    one = markup_vote.answers_of(case, [row] * 3, world.snapshots)

    assert (one.case_id, one.event, len(one.answers), same_cut(one)) == (LD_CARD.case_id, "LD", 3, True)
    recall = by_characters(one, one.answers[0].underline).recall
    assert recall == pytest.approx(row["scores"]["underline_recall"])
    assert voted(one) == one.answers[0].cut


def test_two_markup_answers_for_one_card_are_refused(tmp_path: Path) -> None:
    folder = tmp_path / "complex_reasoning" / "card.markup"
    folder.mkdir(parents=True)
    saved = {
        "request": {"prompt": {"variables": {"research_need": "an invented need"}}},
        "response": {
            "usage": {"input_tokens": 1000, "output_tokens": 1000},
            "route": {"model_id": "claude-sonnet-5-6"},
        },
    }
    pricing = markup_vote.ModelPricing.load(markup_vote.REPO_ROOT / "config" / markup_vote.PRICING_FILE_NAME)
    (folder / "a.json").write_text(json.dumps(saved), encoding="utf-8")
    assert markup_vote._markup_costs(tmp_path, pricing) == {"an invented need": pytest.approx(0.012)}

    (folder / "b.json").write_text(json.dumps(saved), encoding="utf-8")
    with pytest.raises(SetupError, match="a second markup answer for one card"):
        markup_vote._markup_costs(tmp_path, pricing)
