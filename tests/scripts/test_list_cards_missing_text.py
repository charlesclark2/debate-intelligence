"""`scripts/list_cards_missing_text.py` over a made-up store (v1-e09-t44).

Nine cards: one goes past a boxed story, one past a heading, one has a power joined to its number, one from
a PDF does too, one lacks nothing, one was cut from pasted text, and one is on a page whose bytes are gone.
One more lacks nothing, and still has a footnote's number and a heading run into a sentence, and
one has a note's whole text inside a sentence, which stays (v1-e09-t21).
Every page and tag is invented; the characters are counted by hand from the pages below
(working agreement 6).
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import sys
from pathlib import Path

import pytest
from tests.fixtures.extraction.build_pdf_fixtures import DrawnLine, PiecedLine, SetOff, pdf_bytes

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

NUMBERED = "The first act was set aside by law."
RUN_IN = "The state paid for most of the work in the first of the two years."
NOTED = (
    f'<p>{NUMBERED}<sup><a href="#fn7">7</a></sup> It was never used.</p>'
    f"<p><strong>Who pays first</strong><br>{RUN_IN}</p>"
)

ITS_NOTE = "The act of 1931 set the second of the two rates."
NOTE_INSIDE = (
    f'<p>The second act<sup class="footnote-ref">3</sup><span class="footnote__note">{ITS_NOTE}</span> '
    f"was used for years.</p><p>{RUN_IN}</p><p>{STORY}</p>"
)

PDF = pdf_bytes(
    [
        [
            DrawnLine(FIRST, 72.0, 700.0, 10.0),
            PiecedLine(("It took 10", SetOff("8"), " bags."), 72.0, 686.0, 10.0),
            DrawnLine(LAST, 72.0, 672.0, 10.0),
        ]
    ]
)

CARDS = {
    "Levees fail": ("https://site.example/heading", HEADING),
    "Floods displace families": ("https://site.example/box", BOX),
    "The cost doubles": ("https://site.example/power", "<p>It costs 1.05<sup>8</sup> times more.</p>"),
    "The grains add up": ("https://site.example/report.pdf", ""),
    "The act was set aside": ("https://site.example/noted", NOTED),
    "The second act worked": ("https://site.example/note-inside", NOTE_INSIDE),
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
            is_pdf = url is not None and url.endswith(".pdf")
            kept = {
                "The cost doubles": ["It costs 1.058 times more."],
                "The act was set aside": [f"{NUMBERED}7 It was never used.", f"Who pays first {RUN_IN}"],
                "The second act worked": [
                    f"The second act3{ITS_NOTE} was used for years.",
                    RUN_IN,
                    STORY,
                ],
            }
            text = (
                f"{FIRST} It took 108 bags. {LAST}"
                if is_pdf
                else "\n\n".join((FIRST, *kept.get(tag, []), LAST))
            )
            notes = '<ol><li id="fn7">The act of 1911.</li></ol>' if block == NOTED else ""
            page = f"<html><body><main><p>{FIRST}</p>{block}<p>{LAST}</p></main>{notes}</body></html>"
            snapshot = await snapshots.create(
                article_id=article.article_id,
                raw_bytes=PDF if is_pdf else (page if url else text).encode(),
                extracted_text=text,
                canonical_url=article.canonical_url,
                retrieved_at=FixedClock().now(),
                extractor_version="trafilatura/html-1+x" if url else "user-supplied-text-1",
                provenance_mode=(ProvenanceMode.PUBLISHER_RETRIEVED if url else ProvenanceMode.USER_SUPPLIED),
                access_status=AccessStatus.ACCESSIBLE if url else AccessStatus.UNKNOWN,
                content_type="application/pdf" if is_pdf else "text/html" if url else "text/plain",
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
        "The grains add up",
        "The act was set aside",
        "The second act worked",
        "The state reviews every plan",
        "The study was long",
    ]
    assert re.findall("|".join(CARDS), text) == order
    assert "https://site.example/box" in text
    assert f"Missing {len(STORY)} characters: boxed text" in text
    assert "Missing 21 characters: a heading" in text
    assert text.count("Left out or may be wrong: a raised number (1)") == 2
    # A PDF's card is listed once, by its number, and says that no one could compare the rest.
    assert text.count("The rest could not be checked: it was cut from a PDF") == 1
    assert text.count("A new cut takes out or sets right: 1 mark of a footnote, 1 heading run into") == 1
    (inside,) = re.findall(r"# Cards with a footnote's whole text in a sentence\n(.*?)\n# ", text, re.DOTALL)
    assert re.findall("|".join(CARDS), inside) == ["The second act worked"]
    assert "1 note" in inside
    # The list says what is missing, and leaves the page's words on the page.
    assert STORY not in text
    assert ITS_NOTE not in text
    assert listed.stat().st_mode & 0o077 == 0
    printed = capsys.readouterr()
    assert (
        "9 cards: 4 lack text or may show it wrongly, 2 could not be checked, 3 lack nothing" in printed.out
    )
    assert (
        "a footnote's mark or a heading run into a sentence: 1 card, 1 of them lacks nothing" in printed.out
    )
    assert "a footnote's whole text in a sentence: 1 card" in printed.out
    assert [tag for tag in CARDS if tag in printed.out + printed.err] == []
    assert "site.example" not in printed.out + printed.err
    assert tree_of(store) == before


def test_the_list_is_never_written_into_a_repository(store: Path, tmp_path: Path) -> None:
    (tmp_path / "checkout" / ".git").mkdir(parents=True)
    inside = tmp_path / "checkout" / "docs" / "cards.md"
    assert script.main(["--store", str(store), "--output", str(inside)]) == 2
    assert not inside.exists()
