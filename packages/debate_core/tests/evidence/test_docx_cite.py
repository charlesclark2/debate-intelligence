"""A web cut's Word file with its cite finished: the cite's words change, and nothing else (`v1-e42-t27`).

That the worker's own file is one this takes is
`packages/debate_core/tests/application/test_cut_job_on_a_page_with_a_gap_in_its_cite.py`'s.
"""

from __future__ import annotations

import io
import re
import zipfile

import docx
import pytest
from tests.fixtures.card.card_world import REPOSITORY_ROOT

from debate_core.domain import CitationField, SpanStyle, VerificationStatus
from debate_core.evidence.card_rendering import CardToRender, CiteText
from debate_core.evidence.docx_cite import CiteNotReplaced, with_cite
from debate_core.evidence.docx_renderer import render_cards_docx
from debate_core.evidence.format_profile import load_format_profiles
from debate_core.evidence.manifest import MANIFEST_VERSION, CardManifest, SnapshotReference
from debate_core.testing.builders import (
    build_card,
    build_card_span,
    build_citation,
    build_source_snapshot,
)
from debate_core.testing.fakes.clock_and_ids import FAKE_EPOCH

PROFILE = load_format_profiles(REPOSITORY_ROOT / "config" / "format_profiles")["team-default"]
MARKED = CiteText(
    "[ADD AUTHOR] 26", '[ADD AUTHOR] 26 [[ADD AUTHOR]; "Silt"; https://harbor.example/a?b=1&c=2]'
)
FINISHED = CiteText(
    "Quell & <Sons> 26", 'Quell & <Sons> 26 [Quell & <Sons>; "Silt \\1 \\g<0>"; added by hand]'
)
TEXT = "Silt rises. [ADD AUTHOR] is in the article too.\nA second paragraph & <more>."


def written(cite: CiteText = MARKED) -> bytes:
    """The Word file of a card with no author, as the worker's exporter asks for it."""
    spans = (
        build_card_span(start_offset=0, end_offset=11),
        build_card_span(span_id="01J" + "1" * 23, start_offset=5, end_offset=10, style=SpanStyle.HIGHLIGHT),
    )
    card = build_card(
        evidence_text=TEXT,
        evidence_end_offset=len(TEXT),
        spans=spans,
        citation=build_citation(verified=True).evolve(authors=CitationField[tuple[str, ...]]()),
        verification_status=VerificationStatus.UNVERIFIED,
    )
    manifest = CardManifest(
        manifest_version=MANIFEST_VERSION,
        generated_at=FAKE_EPOCH,
        cards=(card,),
        snapshots=(SnapshotReference.of(build_source_snapshot()),),
    )
    item = CardToRender(card, cite, ("CITATION_UNVERIFIED",), marks_cite=False, cite_gaps=("authors",))
    return render_cards_docx(manifest, [item], PROFILE)


def parts_of(document: bytes) -> list[tuple[str, bytes]]:
    with zipfile.ZipFile(io.BytesIO(document)) as package:
        return [(name, package.read(name)) for name in package.namelist()]


def test_a_cut_cards_word_file_changes_in_its_cites_words_and_in_no_other_byte() -> None:
    before = written()

    after = with_cite(before, FINISHED, marks=["[ADD AUTHOR]"])

    then, now = parts_of(before), parts_of(after)
    assert [name for (name, was), (_, is_) in zip(then, now, strict=True) if was != is_] == [
        "word/document.xml"
    ]
    cites = re.compile(rb"<w:t[^>]*>[^<]*</w:t>")
    was, is_ = (dict(parts)["word/document.xml"].split(b"</w:p>") for parts in (then, now))
    assert (was[0], was[2:]) == (is_[0], is_[2:]), "the tag, and the card's text with its marks"
    assert cites.sub(b"", was[1]) == cites.sub(b"", is_[1]), "the cite's own formatting"
    paragraph = docx.Document(io.BytesIO(after)).paragraphs[1]
    assert [run.text for run in paragraph.runs] == [FINISHED.short_cite, FINISHED.cite_line]
    assert with_cite(before, FINISHED, marks=["[ADD AUTHOR]"]) == after


def test_a_word_file_that_is_not_one_cut_card_with_those_marks_is_refused_without_its_words() -> None:
    def rewritten(old: bytes, new: bytes) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as package:
            for name, data in parts_of(written()):
                package.writestr(name, data.replace(old, new))
        return buffer.getvalue()

    empty = io.BytesIO()
    zipfile.ZipFile(empty, "w").close()
    refused = {
        "no zip": b"PK-not-a-zip",
        "no main part": empty.getvalue(),
        "no mark": written(CiteText("Quell 26", "Quell 26 [Mara Quell]")),
        "one paragraph": rewritten(b"</w:p>", b""),
        "a third run in the cite": rewritten(b"</w:r></w:p>", b"</w:r><w:r><w:t>x</w:t></w:r></w:p>"),
    }

    for what, document in refused.items():
        with pytest.raises(CiteNotReplaced) as problem:
            with_cite(document, FINISHED, marks=["[ADD AUTHOR]"])
        assert "Quell" not in str(problem.value) and "Silt" not in str(problem.value), what
