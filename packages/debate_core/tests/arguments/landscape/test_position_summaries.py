"""What code refuses of a model's summary of a position, and when a saved one is kept (`v1-e32-t70`).

Every position, tag and name is invented: a topic about city bike lanes.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pytest

from debate_core.arguments.landscape.position_summaries import (
    PositionInputs,
    SummaryInput,
    SummaryVocabulary,
    answer_problems,
    as_today,
    digest_of,
    still_stands,
)
from debate_core.domain.landscape import PositionKind
from debate_core.domain.landscape_summaries import (
    PositionSummaryAnswer,
    SavedSentence,
    SavedSummary,
    SummaryOutcome,
    SummarySentence,
)

PROMPT = Path(__file__).resolve().parents[5] / "prompts" / "landscape" / "position_summary.md"

DESCRIPTION = "Says new bike lanes hurt small shops and cost the city 1.5 million dollars."
INPUTS = (
    SummaryInput("description", DESCRIPTION),
    SummaryInput("impact", "empty storefronts wipe out jobs and drain the city budget by 40 percent"),
    SummaryInput("link", "bike lanes remove the curbside parking small shops on alder street rely on"),
    SummaryInput("tag", "downtown customers drive and will not come if they cannot park says alvarez"),
    SummaryInput("tag", "lost sales tax means cuts to bus service"),
    SummaryInput("plank", "move the lanes off alder street"),
)
VOCABULARY = SummaryVocabulary(frozenset({"nepa"}))
GOOD = "Teams say new bike lanes take away parking that small shops need, so those shops close."


def held(**changes: object) -> PositionInputs:
    fields: dict[str, object] = {
        "topic_id": "bike-lanes",
        "position_id": "shops-da",
        "kind": PositionKind.DA,
        "label": "Shops DA",
        "description": DESCRIPTION,
        "teams": 3,
        "inputs": INPUTS,
        "tags": 3,
        "shared_tags": 1,
        "words_taken_out": 0,
    }
    return PositionInputs(**(fields | changes))  # pyright: ignore[reportArgumentType]


def answer(*texts: str, supports: tuple[str, ...] = ("i3", "i4")) -> PositionSummaryAnswer:
    return PositionSummaryAnswer(
        sentences=tuple(SummarySentence(text=text, supports=supports) for text in texts)
    )


def problems(given: PositionSummaryAnswer) -> set[str]:
    return {one.type for one in answer_problems(given, held(), VOCABULARY)}


@pytest.mark.parametrize(
    "good",
    [
        GOOD,
        "They say one lost street can cost the city 1.5 million dollars.",
        "The harm falls first on Alder Street, where NEPA reviews are slow.",
        "Some versions say the lanes should move, and others say to stop building them.",
    ],
)
def test_a_plain_sentence_its_inputs_support_passes(good: str) -> None:
    assert problems(answer(good)) == set()
    assert problems(PositionSummaryAnswer(sentences=())) == set()


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (answer(GOOD, supports=("i9",)), "support_unknown"),
        (answer(GOOD, supports=("i1",)), "support_missing"),
        (answer(GOOD, supports=("i3", "i3")), "support_twice"),
        (answer("Teams say " + "shops close " * 15 + "soon."), "sentence_too_long"),
        (answer(*["They say " + "neighborhoodstorefronts " * 9 + "close."] * 2), "too_long"),
        (answer('Teams say "shops close" soon.'), "marks"),
        (answer("Teams say **shops** close."), "marks"),
        (answer("Teams say shops close. They lose jobs."), "one_sentence"),
        (answer("Alvarez says shops close."), "first_word"),
        (answer("Teams cite Alvarez on parking."), "capital"),
        (answer("Teams cite Álvarez on parking."), "capital"),
        # 40 percent is in an input, where a decimal point may have been lost, and not in the description.
        (answer("Teams say sales fall 40 a year.", supports=("i2",)), "number"),
        (answer("Teams say sales fall by forty.", supports=("i2",)), "number"),
        (answer("Teams say it costs 15 million dollars."), "number"),
        (answer("Teams say shops lose ½ of their sales."), "number"),
        (answer("The claim is that most small teams say shops close."), "counts_teams"),
        (answer("They say bike lanes remove the curbside parking small shops need."), "copied"),
        (answer("Teams want to move the lanes off Alder Street."), "copied"),
    ],
)
def test_a_summary_that_breaks_a_rule_is_refused_for_that_rule(
    given: PositionSummaryAnswer, expected: str
) -> None:
    assert expected in problems(given)


def test_every_first_word_the_prompt_lists_passes_every_check() -> None:
    line = re.search(r"^- Start each sentence with (.+)\.$", PROMPT.read_text(encoding="utf-8"), re.MULTILINE)
    assert line is not None
    words = re.split(r", | or ", line[1])

    assert len(words) == 11
    for word in words:
        assert problems(answer(f"{word} shops close when parking goes away.")) == set(), word


def test_a_problem_quotes_nothing_of_the_answer() -> None:
    """A retry's prompt and its cassette carry the problems, so a name in one would be sent again."""
    found = answer_problems(answer('Alvarez says "most teams" follow Alvarez 40.'), held(), VOCABULARY)

    assert len(found) >= 4
    assert not any("lvarez" in one.msg or "40" in one.msg for one in found)


@pytest.mark.parametrize(
    ("changes", "clears"),
    [({}, True), ({"teams": 1}, False), ({"tags": 2}, False), ({"shared_tags": 0}, False)],
)
def test_the_minimum_is_two_teams_three_tags_and_one_tag_two_teams_read(
    changes: dict[str, object], clears: bool
) -> None:
    assert held(**changes).clears_the_minimum is clears


def saved(cites: tuple[int, ...] = (2, 3)) -> SavedSummary:
    return SavedSummary(
        topic_id="bike-lanes",
        position_id="shops-da",
        prompt_version="1.0.0",
        model_id="a-model",
        description=digest_of(DESCRIPTION),
        inputs=tuple(one.digest for one in INPUTS[1:]),
        outcome=SummaryOutcome.WRITTEN,
        sentences=(SavedSentence(text=GOOD, cites=tuple(INPUTS[at].digest for at in cites)),),
        written_on=date(2026, 12, 30),
    )


def new(number: int) -> SummaryInput:
    return SummaryInput("tag", f"a new claim about lane {'x' * number}")


@pytest.mark.parametrize(
    ("changes", "stands"),
    [
        ({"inputs": (INPUTS[0], *reversed(INPUTS[1:])), "teams": 9}, True),
        # Three of six inputs are new, then four of seven.
        ({"inputs": (*INPUTS[:4], new(1), new(2), new(3))}, True),
        ({"inputs": (*INPUTS[:4], new(1), new(2), new(3), new(4))}, False),
        # An input it cites is gone, though the rest are all held.
        ({"inputs": (*INPUTS[:3], *INPUTS[4:])}, False),
        ({"description": "Says something else."}, False),
    ],
)
def test_a_saved_summary_stands_while_what_it_cites_and_half_the_inputs_are_held(
    changes: dict[str, object], stands: bool
) -> None:
    assert still_stands(saved(), held(**changes)) is stands


def test_a_saved_summary_is_read_again_with_todays_ids() -> None:
    today = held(inputs=(INPUTS[0], *reversed(INPUTS[1:])))

    assert as_today(saved(), today).sentences[0].supports == ("i5", "i4")
