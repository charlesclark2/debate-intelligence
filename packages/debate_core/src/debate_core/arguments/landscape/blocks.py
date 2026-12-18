"""Blocks: the cards a model reads together, from their headings and tags in file order (`v1-e32-t66`).

`v1-e32-t65` measured that a card's placed neighbours never give it the right position, and that the parser
keeps no block boundaries, only each card's raw heading path and its place in the file. The hypothesis this
task tests is that a model reading a block's tags in order (a counterplan's text, then its solvency; a
disadvantage's uniqueness, then its link) can tell a card's argument where its own headings cannot. The PM's
rulings of 2026-11-25 define what it reads.

## The block (:func:`document_blocks`)

A card the matcher left for review (nothing placed it, or only its tag's keyword, under the review
threshold) is read in its **deciding section**: the deepest section over it that holds a card placed at or
above the threshold, t65's `nearest` with `counted` placements. A section is a prefix of the raw heading
path, so the document itself (the empty prefix) is the outermost. Where no section over the card holds one,
nothing in its file is placed, and its block is the whole document. The block is **every card under that
section, in file order**: the cards it asks about and the cards around them.

* A section is keyed by its raw path, so two headings written alike far apart (`OFF` twice) are one
  section. Such a block is sent as one, in file order, with a break where one stretch of the file ends
  and the next begins (:attr:`Block.breaks`, the PM's ruling 1).
* A block asks about **the cards whose block it is**: each card left for review is asked about exactly once,
  in its own deciding section's block. A card left for review that sits in the block but has a deeper
  deciding section of its own is shown, and asked about in its own block.

## What a block sends (:func:`block_input`)

The block's own headings, outermost first, and whether one is an answer heading; then its cards in file
order, each with its tag, its headings below the block's (with the answer flag) when they change from the
card before, and an item label when the call asks about it. Every text is already what may be sent: a
:class:`BlockCard` holds its tag and headings as the per-card stage scrubs them
(:func:`read_block_cards`), and nothing else. **Never** an evidence body, an excerpt, a cite, a school, a
team code, a team name, a debater name, a file side, or a placement: a card says only whether it was placed
surely (which decides sections) and whether it is left for review, and neither is sent.

## The calls (:func:`block_calls`)

Whole blocks, at most :data:`BLOCK_BATCH_SIZE` cards asked per call, in the order given. A block asking
more is split across calls of at most that many, each showing the whole block (the PM's ruling 3).

## What a card's answer is kept under (:func:`block_card_fingerprint`)

A digest of the card's own fingerprint (its headings and tag), its place in the block and the block's sent
input, so the same card read in another block, or in the same block after any of its tags change, is
another key: a block's answer is never served for a card read elsewhere.

Pure: values in, values out. Nothing here logs, and every value holding card text withholds it from its
`repr`.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Final

from pydantic import JsonValue

from debate_core.arguments.landscape.headings import NormalizedHeading
from debate_core.arguments.landscape.matcher import PositionMatcher, read_items
from debate_core.arguments.landscape.model_stage import prompt_variables, sent_headings
from debate_core.arguments.landscape.review_queue import DEFAULT_REVIEW_THRESHOLD, needs_review
from debate_core.arguments.landscape.seeding import SeedSource
from debate_core.arguments.landscape.source_headings import (
    CaselistNames,
    heading_path,
    normalize_source_heading,
)
from debate_core.arguments.landscape.tag_scrub import NO_NAMES, DisclosedNames, card_tag
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_classification import ItemKind

__all__ = [
    "BLOCK_BATCH_SIZE",
    "BREAK",
    "Block",
    "BlockCall",
    "BlockCard",
    "block_calls",
    "block_card_fingerprint",
    "block_input",
    "block_prompt_variables",
    "document_blocks",
    "read_block_cards",
]

BLOCK_BATCH_SIZE: Final = 20
"""Cards asked about in one call, as the per-card stage asks: twenty answers fit an output cap of 2,048."""

BREAK: Final = "the block continues further on in the file, under the same headings"
"""What a block sends between two stretches of the file it is read from (the PM's ruling 1)."""


@dataclass(frozen=True, slots=True)
class BlockCard:
    """One card of a document as a block reads it: what may be sent, and two flags that are not."""

    item_id: str
    fingerprint: str
    """The card's own fingerprint, as stage one reads it: its headings and its tag."""
    path: tuple[str, ...] = field(repr=False)
    """The raw headings over it, as the reader cut them: only to find its sections; never sent."""
    levels: tuple[NormalizedHeading, ...] = field(repr=False)
    """One per raw heading of `path`, as a model may be shown it; a heading the scrub empties has no text."""
    tag: str | None = field(repr=False)
    """Its tag as a model may be shown it: words, with no school, team code or disclosing team's name."""
    counted: bool
    """Placed at or above the review threshold: what makes a section over it decide. Never sent."""
    left_for_review: bool
    """Nothing placed it, or only its tag's keyword under the threshold: what a block asks about."""


@dataclass(frozen=True, slots=True)
class Block:
    """A deciding section's cards, in file order, and the cards it asks about."""

    document: str
    depth: int
    """How many raw headings the section has: 0 for the whole document."""
    cards: tuple[BlockCard, ...] = field(repr=False)
    """Every card under the section, in file order."""
    breaks: frozenset[int]
    """The indexes in `cards` where a later stretch of the file begins: empty for a block in one stretch."""
    asked: tuple[int, ...]
    """The indexes in `cards` of the cards whose block this is, each left for review, in file order."""

    @property
    def headings(self) -> tuple[NormalizedHeading, ...]:
        """The section's own headings as sent, outermost first, those the scrub emptied left out."""
        return tuple(one for one in self.cards[0].levels[: self.depth] if one.text)

    @property
    def digest(self) -> str:
        """SHA-256 of what the block sends, without any item label."""
        return _digest(block_input(self, {}))


def _digest(value: object) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_block_cards(
    source: SeedSource,
    matcher: PositionMatcher,
    names: CaselistNames,
    codes: Collection[str],
    disclosed: DisclosedNames = NO_NAMES,
    *,
    threshold: float = DEFAULT_REVIEW_THRESHOLD,
) -> tuple[BlockCard, ...]:
    """Every card of `source` in file order, placed by `matcher` and scrubbed for a block.

    A card's tag is read by :func:`~debate_core.arguments.landscape.tag_scrub.card_tag` without the
    disclosing teams' names, the caselist's schools, any team code or any of the `disclosed` names; each raw
    heading is normalized as the matcher normalizes it and scrubbed by
    :func:`~debate_core.arguments.landscape.model_stage.sent_headings`, as the per-card stage sends headings.
    The card's cite and evidence are never read.
    """
    own = tuple(name for team in source.teams for name in team.names if name.strip())
    tags = {card.tag for card in source.cards if card.tag is not None}
    placed: dict[str, tuple[bool, bool]] = {}
    found: list[BlockCard] = []
    cards = iter(source.cards)
    for item in read_items(source, names):
        if item.kind is not ItemKind.CARD:
            continue
        card = next(cards)
        flags = placed.get(item.fingerprint)
        if flags is None:
            result = matcher.place(item)
            review = needs_review(result, threshold)
            flags = placed[item.fingerprint] = (not review and result.position_id is not None, review)
        path = heading_path(card.tag, card.section_path, tags)
        levels: list[NormalizedHeading] = []
        for raw in path:
            normalized = normalize_source_heading(raw, list(own), names)
            kept = sent_headings((normalized,), codes, disclosed)
            levels.append(kept[0] if kept else NormalizedHeading(text="", answer=normalized.answer))
        found.append(
            BlockCard(
                item_id=item.item_id,
                fingerprint=item.fingerprint,
                path=path,
                levels=tuple(levels),
                tag=card_tag(card.tag, own, names, codes, disclosed),
                counted=flags[0],
                left_for_review=flags[1],
            )
        )
    return tuple(found)


def document_blocks(document: str, cards: Sequence[BlockCard]) -> tuple[Block, ...]:
    """The blocks of one document's `cards` (in file order) that ask about something, in the order of the
    first card each asks about."""
    counted = {card.path[:depth] for card in cards if card.counted for depth in range(len(card.path) + 1)}
    asked_by_depth: dict[tuple[str, ...], list[int]] = {}
    for index, card in enumerate(cards):
        if not card.left_for_review:
            continue
        depth = next((depth for depth in range(len(card.path), -1, -1) if card.path[:depth] in counted), 0)
        asked_by_depth.setdefault(card.path[:depth], []).append(index)
    blocks: list[Block] = []
    for prefix, asked in asked_by_depth.items():
        members = [index for index, card in enumerate(cards) if card.path[: len(prefix)] == prefix]
        position = {index: at for at, index in enumerate(members)}
        blocks.append(
            Block(
                document=document,
                depth=len(prefix),
                cards=tuple(cards[index] for index in members),
                breaks=frozenset(at for at in range(1, len(members)) if members[at] != members[at - 1] + 1),
                asked=tuple(position[index] for index in asked),
            )
        )
    return tuple(blocks)


def block_card_fingerprint(block: Block, index: int) -> str:
    """What the answer for `block`'s card at `index` is kept under: its fingerprint, place and block."""
    return _digest({"card": block.cards[index].fingerprint, "at": index, "block": block.digest})


def block_input(block: Block, labels: Mapping[int, str]) -> dict[str, JsonValue]:
    """What `block` sends, with `labels` naming the cards this call asks about by their index in it."""
    entries: list[JsonValue] = []
    previous: tuple[NormalizedHeading, ...] | None = None
    for index, card in enumerate(block.cards):
        if index in block.breaks:
            entries.append({"break": BREAK})
            previous = None
        below = tuple(one for one in card.levels[block.depth :] if one.text)
        entry: dict[str, JsonValue] = {"tag": card.tag}
        if below != previous:
            entry["headings"] = [one.text for one in below]
            entry["under_an_answer_heading"] = any(one.answer for one in below)
            previous = below
        if index in labels:
            entry["item"] = labels[index]
        entries.append(entry)
    return {
        "headings": [one.text for one in block.headings],
        "under_an_answer_heading": any(one.answer for one in block.headings),
        "cards": entries,
    }


@dataclass(frozen=True, slots=True)
class BlockCall:
    """One call: its blocks, each with the indexes of the cards this call asks about, in label order."""

    parts: tuple[tuple[Block, tuple[int, ...]], ...] = field(repr=False)

    @property
    def asked(self) -> tuple[tuple[Block, int], ...]:
        """Every card the call asks about, as (block, index), in the order of its item labels."""
        return tuple((block, index) for block, indexes in self.parts for index in indexes)

    @property
    def size(self) -> int:
        return sum(len(indexes) for _, indexes in self.parts)


def block_calls(blocks: Iterable[Block], size: int = BLOCK_BATCH_SIZE) -> list[BlockCall]:
    """`blocks` in calls of whole blocks, at most `size` cards asked in each, in the order given; a block
    asking more than `size` is split across calls of at most `size`, each showing the whole block."""
    if size < 1:
        raise ValueError(f"a call asks about at least one card; got {size}")
    calls: list[BlockCall] = []
    current: list[tuple[Block, tuple[int, ...]]] = []
    count = 0
    for block in blocks:
        if not block.asked:
            continue
        if len(block.asked) > size:
            if current:
                calls.append(BlockCall(tuple(current)))
                current, count = [], 0
            calls.extend(
                BlockCall(((block, block.asked[start : start + size]),))
                for start in range(0, len(block.asked), size)
            )
            continue
        if count + len(block.asked) > size:
            calls.append(BlockCall(tuple(current)))
            current, count = [], 0
        current.append((block, block.asked))
        count += len(block.asked)
    if current:
        calls.append(BlockCall(tuple(current)))
    return calls


def block_prompt_variables(taxonomy: Taxonomy, call: BlockCall) -> dict[str, JsonValue]:
    """The `landscape.classify_block` variables for one call: the positions, as the per-card stage sends
    them, and the call's blocks, its cards labelled `item-1`, `item-2`... in order, as sorted-key JSON."""
    blocks: list[JsonValue] = []
    number = 0
    for block, indexes in call.parts:
        labels: dict[int, str] = {}
        for index in indexes:
            number += 1
            labels[index] = f"item-{number}"
        blocks.append(block_input(block, labels))
    return {
        "taxonomy_version": taxonomy.taxonomy_version,
        "positions": prompt_variables(taxonomy, ())["positions"],
        "blocks": json.dumps(blocks, sort_keys=True, ensure_ascii=False, indent=1),
    }
