"""Which of a stored card's places a new extraction sets right (v1-e09-t21).

Every sentence is made up. A card is worth cutting again only for what stands inside its own passage, and
only when its text still has it.
"""

from __future__ import annotations

from typing import Final

import pytest

from debate_core.retrieval.extraction import ExtractedContent, ExtractionQuality, NoteKind, RemovedNote
from debate_core.retrieval.passage_in_newer_text import ReadsBetter, reads_better

BEFORE: Final = "The river district voted on Tuesday to rebuild its two oldest levees after a long study."
LAW: Final = "The district may raise the rate by law."
NEXT: Final = "The next year it raised the rate for both of the older wards."
HEADING: Final = "What the data say"
AFTER: Final = "The committee read the figures twice and found that the rate had not moved."
PARAGRAPHS: Final = (BEFORE, f"{LAW} {NEXT}", HEADING, AFTER)
NEWER: Final = ExtractedContent(
    extractor_name="trafilatura",
    extractor_version="trafilatura/html-5+x",
    paragraphs=PARAGRAPHS,
    quality=ExtractionQuality(character_count=sum(map(len, PARAGRAPHS)), paragraph_count=len(PARAGRAPHS)),
    removed_notes=(RemovedNote(kind=NoteKind.NUMBER, paragraph_index=1, offset=len(LAW)),),
)


@pytest.mark.parametrize(
    ("law", "heading", "expected"),
    [
        (f"{LAW}157 {NEXT}", f"{HEADING} {AFTER}", ReadsBetter(notes_marks=1, headings=1)),
        # Run into a word.
        (f"{LAW[:-1]}157. {NEXT}", f"{HEADING}\n\n{AFTER}", ReadsBetter(notes_marks=1)),
        # Already as the new text has it.
        (f"{LAW} {NEXT}", f"{HEADING}\n\n{AFTER}", ReadsBetter()),
    ],
)
def test_reads_better_counts_what_the_passage_still_has(
    law: str, heading: str, expected: ReadsBetter
) -> None:
    text = "\n\n".join((BEFORE, law, heading))
    assert reads_better(text, 0, len(text), NEWER) == expected


def test_reads_better_counts_nothing_outside_the_passage() -> None:
    text = "\n\n".join((BEFORE, f"{LAW}157 {NEXT}", f"{HEADING} {AFTER}"))
    assert reads_better(text, 0, text.index(LAW), NEWER) == ReadsBetter()
    assert reads_better(text, text.index(NEXT), text.index(HEADING), NEWER) == ReadsBetter()
    # A card may end at the mark, or just before it.
    assert reads_better(text, 0, text.index("157") + 3, NEWER) == ReadsBetter(notes_marks=1)
    assert reads_better(text, 0, text.index("157"), NEWER) == ReadsBetter()
