"""Every card already cut whose page says more, or something else, between its first and last words.

`v1-e09-t44`, for the coach. A card cut before the extractor kept boxed text may go past a story, a table
or a heading with no mark, and one cut before it kept formulas (`v1-e09-t75`) may have lost one, or have
104 where its page has 10 to the 4th power. A card from a PDF is looked at for its raised numbers and stacked
fractions alone (`v1-e09-t77`). This reads one local store, runs the check `debate-research
cut` runs (`debate_core.integrations.page_blocks`) over every card in it, and writes the ones that lack
text, those lacking the most first, then the ones that could not be checked. To fix a card, cut it again.

It also extracts each web page anew, from the stored bytes, and lists the cards that a new cut would set right
though they lack nothing: a footnote's number in a sentence, or a heading run into one (`v1-e09-t21`).
A card with a footnote's whole text in a sentence is listed too. That text stays, so a new cut has it again.

It asks no site and no model, and changes nothing in the store: the database is opened read-only, and
each snapshot is loaded by the platform's own reader, which checks its hashes. The list holds the team's
tags, so it is written outside every git working tree, readable by its owner only, and the script prints
counts alone.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

sys.path.insert(0, str(Path(__file__).resolve().parent))

from golden_snapshots import StoreError, read_only_store, snapshot_reader

from debate_core.application.errors import NotFound, SnapshotIntegrityError
from debate_core.application.snapshot_service import SnapshotService
from debate_core.domain import Card, ProvenanceMode
from debate_core.integrations.html_extractor import TrafilaturaExtractor
from debate_core.integrations.local import SqliteArticleRepository, SqliteDatabase
from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.integrations.page_markup import decode_page, parse_page
from debate_core.integrations.page_notes import whole_notes_in_sentences
from debate_core.retrieval.extraction import DocumentKind, ExtractedContent, ExtractionError, document_kind_of
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.retrieval.passage_check import PassageCheck, Uncheckable
from debate_core.retrieval.passage_in_newer_text import ReadsBetter, reads_better

DEFAULT_OUTPUT: Final = Path("~/.debate-intelligence/cards-missing-text.md")
REFUSED: Final = 2


@dataclass(frozen=True, slots=True)
class CheckedCard:
    """One stored card, where it came from and what its passage goes past."""

    card: Card
    link: str
    check: PassageCheck
    better: ReadsBetter = ReadsBetter()
    """What a new cut would set right in the text it has."""
    whole_notes: int = 0
    """How many footnotes have their whole text in its sentences, where the page sets it."""


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument(
        "--store", type=Path, required=True, help="the data folder cards are in (~/.debate-research/dev)"
    )
    ap.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT, help=f"the list to write ({DEFAULT_OUTPUT})"
    )
    args = ap.parse_args(argv)
    output: Path = args.output.expanduser().resolve()
    if any((folder / ".git").exists() for folder in output.parents):
        print(
            "refused: the list holds the team's tags, so it is never written into a repository",
            file=sys.stderr,
        )
        return REFUSED
    try:
        with read_only_store(args.store) as database:
            checked = asyncio.run(_checked_cards(database, snapshot_reader(args.store)))
    except StoreError as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    lacking = sorted(
        (one for one in checked if one.check.missing), key=lambda one: -one.check.counted().characters
    )
    unchecked = [one for one in checked if one.check.uncheckable is not None and not one.check.missing]
    better = [
        one for one in checked if one.better and not one.check.missing and one.check.uncheckable is None
    ]
    with_notes = [one for one in checked if one.whole_notes]
    _write_privately(output, _listed(lacking, better, with_notes, unchecked))
    whole = len(checked) - len(lacking) - len(unchecked)
    print(
        f"{len(checked)} cards: {len(lacking)} lack text or may show it wrongly, "
        f"{len(unchecked)} could not be checked, {whole} {'lacks' if whole == 1 else 'lack'} nothing"
    )
    to_set_right = sum(1 for one in checked if one.better)
    print(
        f"a footnote's mark or a heading run into a sentence: {_count(to_set_right, 'card')}, "
        f"{len(better)} of them {'lacks' if len(better) == 1 else 'lack'} nothing"
    )
    print(f"a footnote's whole text in a sentence: {_count(len(with_notes), 'card')}")
    print(f"list: {output}")
    return 0


async def _checked_cards(database: SqliteDatabase, snapshots: SnapshotService) -> list[CheckedCard]:
    rows = database.connection.execute("SELECT document FROM cards ORDER BY created_at, card_id")
    cards = [Card.model_validate_json(row["document"]) for row in rows]
    articles = SqliteArticleRepository(database)
    return [await _checked(card, articles, snapshots) for card in cards if card.evidence_text]


async def _checked(card: Card, articles: SqliteArticleRepository, snapshots: SnapshotService) -> CheckedCard:
    assert card.snapshot_id is not None, "a card with evidence names its snapshot"
    assert card.evidence_start_offset is not None and card.evidence_end_offset is not None
    snapshot = await articles.get_snapshot(card.snapshot_id)
    link = snapshot.retrieved_url or snapshot.canonical_url
    if snapshot.provenance_mode is ProvenanceMode.USER_SUPPLIED:
        return CheckedCard(card, link, PassageCheck(uncheckable=Uncheckable.NOT_A_WEB_PAGE))
    try:
        loaded = await snapshots.load(snapshot)
    except (NotFound, SnapshotIntegrityError):
        return CheckedCard(card, link, PassageCheck(uncheckable=Uncheckable.PAGE_MISSING))
    check = PageTextPassageCheck().check(
        loaded.raw_bytes,
        content_type=snapshot.content_type,
        text=loaded.normalized.text,
        start=card.evidence_start_offset,
        end=card.evidence_end_offset,
    )
    newer = _extracted_anew(loaded.raw_bytes, snapshot.content_type, link)
    if newer is None:
        return CheckedCard(card, link, check)
    passage = (card.evidence_start_offset, card.evidence_end_offset)
    better = reads_better(loaded.normalized.text, *passage, newer)
    notes = _whole_notes_in(card, loaded.raw_bytes, snapshot.content_type)
    return CheckedCard(card, link, check, better, notes)


def _whole_notes_in(card: Card, raw: bytes, content_type: str | None) -> int:
    """How many of the notes that a page sets in its sentences a card has."""
    passage = _letters(card.evidence_text or "")
    notes = whole_notes_in_sentences(parse_page(decode_page(raw, content_type)))
    return sum(_letters(note) in passage for note in notes)


def _letters(text: str) -> str:
    """A text without its numbers: one version of the extractor gives a note's own number, another does not."""
    return re.sub(r"[\W\d_]+", "", text).casefold()


def _extracted_anew(raw: bytes, content_type: str | None, link: str) -> ExtractedContent | None:
    """A stored web page's text as it would be read today; None for a PDF, or a page that cannot be read."""
    page = FetchResult(
        requested_url=link,
        final_url=link,
        elapsed_ms=0.0,
        fetched_at=datetime.now(UTC),
        body=raw,
        content_type=content_type,
    )
    try:
        if document_kind_of(raw, content_type) is not DocumentKind.HTML:
            return None
        return TrafilaturaExtractor().extract(page)
    except ExtractionError:
        return None


def _listed(
    lacking: Sequence[CheckedCard],
    better: Sequence[CheckedCard],
    with_notes: Sequence[CheckedCard],
    unchecked: Sequence[CheckedCard],
) -> str:
    lines = [
        "# Cards that leave out part of their article",
        "",
        "Each of these goes past text its page shows between the card's first and last words, or may show a",
        "formula or a raised number wrongly, such as 104 for 10 to the 4th power. Do not read one in a round",
        "until you have looked at the page. To fix it, cut it again. Those missing the most come first.",
    ]
    for number, one in enumerate(lacking, start=1):
        counts = one.check.counted().missing
        words = [count for count in counts if not count.kind.is_a_sign]
        signs = [count for count in counts if count.kind.is_a_sign]
        lines += ["", f"## {number}. {one.card.tag}", ""]
        if words:
            kinds = ", ".join(f"{count.kind.in_words} ({count.characters})" for count in words)
            lines.append(f"* Missing {sum(count.characters for count in words)} characters: {kinds}")
        if signs:
            kinds = ", ".join(f"{count.kind.in_words} ({count.pieces})" for count in signs)
            lines.append(f"* Left out or may be wrong: {kinds}")
        if one.check.uncheckable is not None:
            lines.append(f"* The rest could not be checked: {one.check.uncheckable.in_words}")
        if one.better:
            lines.append(_set_right(one.better))
        lines += _where(one)
    lines += [
        "",
        "# Cards that read better when cut again",
        "",
        "These lack no text. Each has a footnote's number in a sentence, or a heading run into one.",
    ]
    for one in better:
        lines += ["", f"## {one.card.tag}", "", _set_right(one.better), *_where(one)]
    lines += [
        "",
        "# Cards with a footnote's whole text in a sentence",
        "",
        "The page shows the note where its number stands, so the card has it too, and a new cut keeps it.",
        "Know where the note is before you read one. A card here may be in another part of this list as well.",
    ]
    for one in with_notes:
        lines += [
            "",
            f"## {one.card.tag}",
            "",
            f"* Has {_count(one.whole_notes, 'note')} in it",
            *_where(one),
        ]
    lines += ["", "# Cards that could not be checked", "", "Nothing is known against these, or for them."]
    for one in unchecked:
        assert one.check.uncheckable is not None
        lines += ["", f"## {one.card.tag}", "", f"* {one.check.uncheckable.in_words}"]
        if one.better:
            lines.append(_set_right(one.better))
        lines += _where(one)
    return "\n".join(lines) + "\n"


def _set_right(better: ReadsBetter) -> str:
    said: list[str] = []
    if better.notes_marks:
        said.append(f"{_count(better.notes_marks, 'mark')} of a footnote")
    if better.headings:
        said.append(f"{_count(better.headings, 'heading')} run into a sentence")
    return f"* A new cut takes out or sets right: {', '.join(said)}"


def _count(number: int, what: str) -> str:
    return f"{number} {what}{'' if number == 1 else 's'}"


def _where(one: CheckedCard) -> list[str]:
    return [f"* Source: {one.link}", f"* Cut on {one.card.created_at.date().isoformat()}"]


def _write_privately(path: Path, text: str) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    partial = path.with_name(f".{path.name}.partial")
    partial.unlink(missing_ok=True)
    with open(os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(partial, path)


if __name__ == "__main__":
    raise SystemExit(main())
