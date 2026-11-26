"""The block a card is classified in, and what it sends (`v1-e32-t66`, the PM's rulings of 2026-11-25).

Every block, input and call below is worked out by hand from the planted cards, never produced by the code
under test. Every heading, tag, cite, school and team code is invented.
"""

from __future__ import annotations

import json
from typing import Any

from debate_core.arguments.landscape.blocks import (
    BREAK,
    Block,
    BlockCard,
    block_calls,
    block_card_fingerprint,
    block_input,
    block_prompt_variables,
    document_blocks,
    read_block_cards,
)
from debate_core.arguments.landscape.headings import NormalizedHeading
from debate_core.arguments.landscape.matcher import PositionMatcher
from debate_core.arguments.landscape.model_stage import prompt_variables
from debate_core.arguments.landscape.seeding import SeedCard, SeedSource, SeedTeam
from debate_core.arguments.landscape.source_headings import CaselistNames
from debate_core.domain.caselist import Side
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_classification import OverrideRules

DOCUMENT = "d" * 64


def card(
    number: int,
    *path: str,
    counted: bool = False,
    left: bool = False,
    tag: str | None = None,
) -> BlockCard:
    """A card already scrubbed: its levels are its headings lower-cased, `AT ...` an answer heading."""
    return BlockCard(
        item_id=f"{DOCUMENT}:{number * 3}",
        fingerprint=f"{number:064x}",
        path=tuple(path),
        levels=tuple(
            NormalizedHeading(
                text=heading.lower().removeprefix("at ").strip(), answer=heading.startswith("AT ")
            )
            for heading in path
        ),
        tag=tag if tag is not None else f"tag {number}",
        counted=counted,
        left_for_review=left,
    )


def ids(block: Block) -> list[str]:
    return [one.item_id for one in block.cards]


def at(number: int) -> str:
    return f"{DOCUMENT}:{number * 3}"


# ------------------------------------------------------------------------------------------------
# The block: the deciding section in file order
# ------------------------------------------------------------------------------------------------

# By hand: card 2 is the only placed card, so the sections holding one are the document, `1NC` and
# `1NC > Spending DA`. Card 0 and card 1 sit under `1NC > Off`, which holds none, so `1NC` decides: cards 0
# to 3. Card 3 sits under `1NC > Spending DA > Link`; `1NC > Spending DA` decides for it: cards 2 and 3.
# Card 4 sits under `2NC`, which holds none, nor does anything over it but the document: all five cards.
FIVE = (
    card(0, "1NC", "Off", left=True),
    card(1, "1NC", "Off", left=True),
    card(2, "1NC", "Spending DA", counted=True),
    card(3, "1NC", "Spending DA", "Link", left=True),
    card(4, "2NC", left=True),
)


def test_a_card_left_for_review_is_read_in_its_deciding_section_in_file_order() -> None:
    first, second, third = document_blocks(DOCUMENT, FIVE)

    assert (first.depth, ids(first), first.asked) == (1, [at(0), at(1), at(2), at(3)], (0, 1))
    assert (second.depth, ids(second), second.asked) == (2, [at(2), at(3)], (1,))
    assert (third.depth, ids(third), third.asked) == (0, [at(n) for n in range(5)], (4,))
    assert first.breaks == second.breaks == third.breaks == frozenset()


def test_a_card_whose_own_section_decides_is_shown_in_a_wider_block_but_asked_only_in_its_own() -> None:
    first, second, _ = document_blocks(DOCUMENT, FIVE)

    assert at(3) in ids(first)
    assert 3 not in first.asked
    assert [second.cards[index].item_id for index in second.asked] == [at(3)]


def test_where_nothing_in_the_file_is_placed_the_block_is_the_whole_document() -> None:
    cards = (card(0, "1AC", left=True), card(1, "1AC", "Solvency", left=True), card(2, left=True))

    (block,) = document_blocks(DOCUMENT, cards)

    assert (block.depth, ids(block), block.asked) == (0, [at(0), at(1), at(2)], (0, 1, 2))


def test_a_card_placed_or_decided_is_never_asked_about() -> None:
    cards = (card(0, "1NC", "Off", counted=True), card(1, "1NC", "Off"), card(2, "1NC", "Off", left=True))

    (block,) = document_blocks(DOCUMENT, cards)

    assert block.asked == (2,)
    assert document_blocks(DOCUMENT, cards[:2]) == ()


# ------------------------------------------------------------------------------------------------
# What a block sends
# ------------------------------------------------------------------------------------------------

# By hand: `OFF` holds the placed card 1, so it decides for cards 0 and 3, which lie either side of card 2
# under `Case`. The block is cards 0, 1 and 3, with a break before card 3 (the PM's ruling 1).
SPLIT = (
    card(0, "OFF", left=True, tag="interpretation the aff must defend a plan"),
    card(1, "OFF", "Topicality", counted=True, tag="violation they do not"),
    card(2, "Case", counted=True, tag="the plan solves"),
    card(3, "OFF", left=True, tag="voters fairness and education"),
)


def test_a_section_split_in_the_file_is_one_block_with_a_break_between_its_stretches() -> None:
    (block,) = document_blocks(DOCUMENT, SPLIT)

    assert (ids(block), block.breaks, block.asked) == ([at(0), at(1), at(3)], frozenset({2}), (0, 2))
    assert block_input(block, {0: "item-1", 2: "item-2"}) == {
        "headings": ["off"],
        "under_an_answer_heading": False,
        "cards": [
            {
                "tag": "interpretation the aff must defend a plan",
                "headings": [],
                "under_an_answer_heading": False,
                "item": "item-1",
            },
            {"tag": "violation they do not", "headings": ["topicality"], "under_an_answer_heading": False},
            {"break": BREAK},
            {
                "tag": "voters fairness and education",
                "headings": [],
                "under_an_answer_heading": False,
                "item": "item-2",
            },
        ],
    }


def test_a_cards_headings_are_sent_when_they_change_with_their_answer_flag() -> None:
    cards = (
        card(0, "1AR", "Spending DA", counted=True, tag="no link"),
        card(1, "1AR", "Spending DA", "AT Uniqueness", left=True, tag="deficits are rising now"),
        card(2, "1AR", "Spending DA", "AT Uniqueness", left=True, tag="spending is up"),
        card(3, "1AR", "Spending DA", left=True, tag="no impact"),
    )

    (block,) = document_blocks(DOCUMENT, cards)

    assert block_input(block, {1: "item-1", 2: "item-2", 3: "item-3"}) == {
        "headings": ["1ar", "spending da"],
        "under_an_answer_heading": False,
        "cards": [
            {"tag": "no link", "headings": [], "under_an_answer_heading": False},
            {
                "tag": "deficits are rising now",
                "headings": ["uniqueness"],
                "under_an_answer_heading": True,
                "item": "item-1",
            },
            {"tag": "spending is up", "item": "item-2"},
            {"tag": "no impact", "headings": [], "under_an_answer_heading": False, "item": "item-3"},
        ],
    }


ENTRY_KEYS = {"tag", "headings", "under_an_answer_heading", "item"}


def entry_keys(sent: dict[str, Any]) -> set[str]:
    return {key for entry in sent["cards"] for key in entry}


def test_a_block_sends_headings_tags_and_labels_only_never_a_placement() -> None:
    for cards in (FIVE, SPLIT):
        for block in document_blocks(DOCUMENT, cards):
            sent: dict[str, Any] = block_input(
                block, {index: f"item-{n}" for n, index in enumerate(block.asked, 1)}
            )
            assert set(sent) == {"headings", "under_an_answer_heading", "cards"}
            assert entry_keys(sent) <= ENTRY_KEYS | {"break"}
            entries: list[dict[str, Any]] = sent["cards"]
            assert all(set(entry) == {"break"} for entry in entries if "break" in entry)
            text = json.dumps(sent)
            assert "counted" not in text and "left_for_review" not in text and "position" not in text


# ------------------------------------------------------------------------------------------------
# The calls
# ------------------------------------------------------------------------------------------------


def asking(count: int, number: int) -> Block:
    cards = tuple(card(number * 100 + n, f"Block {number}", left=True) for n in range(count))
    (block,) = document_blocks(DOCUMENT, cards)
    return block


def test_calls_hold_whole_blocks_up_to_twenty_and_split_a_larger_block_each_call_showing_it_whole() -> None:
    three, twenty_five, eighteen, two = asking(3, 1), asking(25, 2), asking(18, 3), asking(2, 4)

    calls = block_calls([three, twenty_five, eighteen, two])

    # By hand: 3 alone (25 more would pass 20); 25 split 20 and 5, each call with the whole block; 18 and 2.
    assert [[(block, len(indexes)) for block, indexes in call.parts] for call in calls] == [
        [(three, 3)],
        [(twenty_five, 20)],
        [(twenty_five, 5)],
        [(eighteen, 18), (two, 2)],
    ]
    assert calls[1].parts[0][1] == tuple(range(20)) and calls[2].parts[0][1] == tuple(range(20, 25))


def test_a_calls_item_labels_run_across_its_blocks_and_its_positions_are_the_per_card_stages() -> None:
    taxonomy = Taxonomy.model_validate(
        {
            "topic_id": "policy-sample-topic",
            "taxonomy_version": "1.0.0",
            "event": "POLICY",
            "positions": [{"id": "spending-da", "label": "Spending DA", "kind": "da", "side": "neg"}],
        }
    )
    (call,) = block_calls([asking(2, 1), asking(1, 2)])

    variables = block_prompt_variables(taxonomy, call)

    assert set(variables) == {"taxonomy_version", "positions", "blocks"}
    assert variables["positions"] == prompt_variables(taxonomy, ())["positions"]
    sent = json.loads(str(variables["blocks"]))
    assert [[entry.get("item") for entry in block["cards"]] for block in sent] == [
        ["item-1", "item-2"],
        ["item-3"],
    ]


# ------------------------------------------------------------------------------------------------
# What an answer is kept under
# ------------------------------------------------------------------------------------------------


def test_a_cards_answer_is_kept_under_its_block_so_another_block_or_a_changed_neighbour_is_another_key() -> (
    None
):
    first, second, third = document_blocks(DOCUMENT, FIVE)
    again, *_ = document_blocks(DOCUMENT, FIVE)
    changed = (FIVE[0], FIVE[1], card(2, "1NC", "Spending DA", counted=True, tag="a new tag"), *FIVE[3:])
    moved, *_ = document_blocks(DOCUMENT, changed)

    assert block_card_fingerprint(first, 0) == block_card_fingerprint(again, 0)
    assert block_card_fingerprint(first, 0) != block_card_fingerprint(moved, 0)
    assert block_card_fingerprint(first, 3) != block_card_fingerprint(second, 1), "card 3 in two blocks"
    assert block_card_fingerprint(first, 0) != block_card_fingerprint(first, 1)
    assert block_card_fingerprint(third, 4) != FIVE[4].fingerprint


# ------------------------------------------------------------------------------------------------
# Reading a source's cards for a block
# ------------------------------------------------------------------------------------------------

SAMPLE = Taxonomy.model_validate(
    {
        "topic_id": "policy-sample-topic",
        "taxonomy_version": "1.0.0",
        "event": "POLICY",
        "positions": [
            {
                "id": "spending-da",
                "label": "Spending DA",
                "kind": "da",
                "side": "neg",
                "aliases": ["spending da"],
            }
        ],
    }
)


def test_a_sources_cards_are_read_scrubbed_with_no_cite_and_with_the_matchers_flags_only() -> None:
    source = SeedSource(
        sha256=DOCUMENT,
        teams=(SeedTeam(identity="one", side=Side.NEG, names=("Maple Grove", "QX")),),
        cards=(
            SeedCard(
                tag="Deficits are falling",
                section_path=("1NC", "Spending DA"),
                first_element_index=0,
                short_cite="Okafor 26",
            ),
            SeedCard(
                tag="Maple Grove: the plan costs trillions",
                section_path=("1NC", "Off"),
                first_element_index=3,
                short_cite="Lindqvist 25",
            ),
        ),
    )
    matcher = PositionMatcher(SAMPLE, OverrideRules(topic_id=SAMPLE.topic_id))

    placed, unplaced = read_block_cards(source, matcher, CaselistNames({}), codes={"qx"})

    assert (placed.counted, placed.left_for_review) == (True, False)
    assert (unplaced.counted, unplaced.left_for_review) == (False, True)
    assert (placed.tag, unplaced.tag) == ("deficits are falling", "the plan costs trillions")
    assert [one.text for one in placed.levels][1:] == ["spending da"]
    (block,) = document_blocks(DOCUMENT, (placed, unplaced))
    sent = json.dumps(block_input(block, {1: "item-1"}))
    assert "okafor" not in sent.lower() and "lindqvist" not in sent.lower() and "maple" not in sent.lower()
    assert "spending-da" not in sent
