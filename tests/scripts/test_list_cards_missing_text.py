"""`scripts/list_cards_missing_text.py` over a made-up store (v1-e09-t44).

Six cards: one goes past a boxed story, one past a heading, one has a power joined to its number, one lacks
nothing, one was cut from pasted text, and one is on a page whose bytes are gone. Every page and tag
is invented; the characters are counted by hand from the pages below (working agreement 6).
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import sys
from pathlib import Path

import pytest

from debate_core.application.snapshot_service import SnapshotService
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.integrations.local import (
    FsSnapshotStore,
    SqliteArticleRepository,
    SqliteCardRepository,
    SqliteDatabase,
)
from debate_core.testing.builders import build_article, build_card, readable_id
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import list_cards_missing_text as script  # noqa: E402

FIRST = "The river district voted on Tuesday to rebuild its two oldest levees after a long study."
LAST = "Work on the north levee is expected to begin in March, once the state has reviewed the plans."
STORY = "Nobody on Mill Lane was hurt that night, but eleven families never moved back to the street."
BOX = f"<aside><p>{STORY}</p></aside>"
HEADING = "<h2>Who pays for the work</h2>"

CARDS = {
    "Levees fail": ("https://site.example/heading", HEADING),
    "Floods displace families": ("https://site.example/box", BOX),
    "The cost doubles": ("https://site.example/power", "<p>It costs 1.05<sup>8</sup> times more.</p>"),
    "Rebuilding starts in March": ("https://site.example/whole", ""),
    "The state reviews every plan": (None, ""),
    "The study was long": ("https://site.example/gone", "<p>Its bytes are lost.</p>"),
}


def tree_of(folder: Path) -> dict[str, str]:
    return {
        str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in folder.rglob("*")
        if path.is_file()
    }


@pytest.fixture
def store(tmp_path: Path) -> Path:
    folder = tmp_path / "store"
    folder.mkdir()
    database = SqliteDatabase.open(folder)
    articles, cards = SqliteArticleRepository(database), SqliteCardRepository(database)
    snapshots = SnapshotService(
        blobs=FsSnapshotStore(folder), clock=FixedClock(), id_generator=SequentialIdGenerator()
    )

    async def plant() -> None:
        for number, (tag, (url, block)) in enumerate(CARDS.items(), start=1):
            article = build_article(
                article_id=readable_id("PAGE", number), canonical_url=url or "https://site.example/pasted"
            )
            await articles.save(article)
            text = "\n\n".join((FIRST, *(["It costs 1.058 times more."] if "<sup>" in block else []), LAST))
            page = f"<html><body><main><p>{FIRST}</p>{block}<p>{LAST}</p></main></body></html>"
            snapshot = await snapshots.create(
                article_id=article.article_id,
                raw_bytes=(page if url else text).encode(),
                extracted_text=text,
                canonical_url=article.canonical_url,
                retrieved_at=FixedClock().now(),
                extractor_version="trafilatura/html-1+x" if url else "user-supplied-text-1",
                provenance_mode=(ProvenanceMode.PUBLISHER_RETRIEVED if url else ProvenanceMode.USER_SUPPLIED),
                access_status=AccessStatus.ACCESSIBLE if url else AccessStatus.UNKNOWN,
                content_type="text/html" if url else "text/plain",
            )
            await articles.save_snapshot(snapshot)
            await cards.create(
                build_card(
                    card_id=readable_id("CARD", number),
                    article_id=article.article_id,
                    snapshot_id=snapshot.snapshot_id,
                    tag=tag,
                    evidence_text=text,
                    evidence_end_offset=len(text),
                    normalized_text_hash=snapshot.normalized_text_hash,
                    normalizer_version=snapshot.normalizer_version,
                    spans=(),
                )
            )
            if url == "https://site.example/gone":
                gone = next(folder.rglob(snapshot.raw_blob_key))
                gone.chmod(0o600)
                gone.unlink()

    asyncio.run(plant())
    database.close()
    return folder


def test_the_list_has_each_card_that_lacks_text_largest_first_and_the_ones_not_checked(
    store: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = tree_of(store)
    listed = tmp_path / "private" / "cards.md"

    assert script.main(["--store", str(store), "--output", str(listed)]) == 0

    text = listed.read_text()
    order = [
        "Floods displace families",
        "Levees fail",
        "The cost doubles",
        "The state reviews every plan",
        "The study was long",
    ]
    assert re.findall("|".join(CARDS), text) == order
    assert "https://site.example/box" in text
    assert f"Missing {len(STORY)} characters: boxed text" in text
    assert "Missing 21 characters: a heading" in text
    assert "Left out or may be wrong: a raised number (1)" in text
    # The list says what is missing, and leaves the page's words on the page.
    assert STORY not in text
    assert listed.stat().st_mode & 0o077 == 0
    printed = capsys.readouterr()
    assert (
        "6 cards: 3 lack text or may show it wrongly, 2 could not be checked, 1 lacks nothing" in printed.out
    )
    assert [tag for tag in CARDS if tag in printed.out + printed.err] == []
    assert "site.example" not in printed.out + printed.err
    assert tree_of(store) == before


def test_the_list_is_never_written_into_a_repository(store: Path, tmp_path: Path) -> None:
    (tmp_path / "checkout" / ".git").mkdir(parents=True)
    inside = tmp_path / "checkout" / "docs" / "cards.md"
    assert script.main(["--store", str(store), "--output", str(inside)]) == 2
    assert not inside.exists()
