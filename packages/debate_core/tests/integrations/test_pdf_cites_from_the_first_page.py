"""What a PDF's first page, a cover sheet or its one DOI, verifies of the PDF's cite (v1-e09-t88).

Each PDF is drawn here and read by the real reader, and its cite is resolved by the real service with saved
Crossref answers. No page, person, journal or repository is a real one.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Sequence
from io import BytesIO
from typing import Any, Final

import pypdf
import pytest
from tests.fixtures.citation.citation_world import CitationWorld
from tests.fixtures.extraction.build_pdf_fixtures import Drawn, DrawnLine, PiecedLine, SetOff, pdf_bytes

from debate_core.application.citation_service import CitationService, format_cite
from debate_core.domain import Article, Citation, ProvenanceMode
from debate_core.integrations.pdf_extractor import PdfMetadataReader

LINK: Final = "https://repository.harbor.example/papers/12"
DOI: Final = "10.5555/silt.2018.4"
CITED: Final = "10.5555/tides.1999.1"
EVERY_FIELD: Final = {"authors", "title", "publication", "published_at"}


def drawn(lines: Sequence[tuple[str, float] | str], top: float = 740.0) -> list[Drawn]:
    """`lines` down a page, 11 points high or as each says; an empty one leaves a gap."""
    placed: list[Drawn] = []
    y = top
    for line in lines:
        text, size = (line, 11.0) if isinstance(line, str) else line
        if text:
            placed.append(DrawnLine(text, 72.0, y, size))
        y -= size * (1.3 if text else 2.5)
    return placed


def pdf(*pages: Sequence[Drawn], info: dict[str, str] | None = None) -> bytes:
    writer = pypdf.PdfWriter(clone_from=pypdf.PdfReader(BytesIO(pdf_bytes(pages))))
    writer.add_metadata({"/CreationDate": "D:20250816110735Z", **(info or {})})
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def work(**changes: Any) -> bytes:
    message = {
        "DOI": DOI,
        "title": ["Silt Rises in the Harbor"],
        "container-title": ["Harbor Law Journal"],
        "author": [{"given": "Mara", "family": "Quell"}, {"given": "Tobin", "family": "Asher"}],
        "issued": {"date-parts": [[2018, 5]]},
    }
    return json.dumps({"status": "ok", "message-type": "work", "message": message | changes}).encode()


def cited(raw: bytes, *, link: str = LINK, answer: tuple[int, bytes] = (404, b"")) -> tuple[Citation, int]:
    """The cite of the PDF `raw`, read from `link`, and how often Crossref, giving `answer`, was asked."""

    async def scenario() -> tuple[Citation, int]:
        world = CitationWorld()
        for doi in (DOI, CITED):
            world.crossref.answer(doi, *answer)
        article = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000001", canonical_url=link, title=link)
        )
        source = await world.add_snapshot(article, raw, link, content_type="application/pdf")
        service = CitationService(
            articles=world.articles,
            snapshots=world.snapshots,
            edit_log=world.edit_log,
            doi_metadata=world.doi_client,
            page_metadata=PdfMetadataReader(),
        )
        return (await service.resolve(article, source)).citation, len(world.crossref.requests)

    return asyncio.run(scenario())


def verified(citation: Citation) -> set[str]:
    return {name for name in EVERY_FIELD if getattr(citation, name).verified}


# The cover sheet ----------------------------------------------------------------------------------


def cover(
    *,
    journal: str = "Harbor Journal of International Law",
    year: str = "2018",
    title: Sequence[str] = ("Silt Rises in the Harbor:", "A Study of Tides"),
    authors: Sequence[str] = ("Mara Quell", "Harbor University, mquell@harbor.example", "Tobin J. Asher"),
    reference: Sequence[str] = (
        "Mara Quell & Tobin J. Asher, Silt Rises in the Harbor: A Study of Tides, 52 Harbor J. Int'l",
        "L. 73 (2018)",
    ),
    twice: bool = False,
) -> bytes:
    """A repository's cover sheet. `twice` draws each line's words two times, as some repositories do."""
    lines: list[tuple[str, float] | str] = [
        journal,
        "Volume 52 | Issue 1",
        "",
        year,
        "",
        *((line, 16.0) for line in title),
        "",
        *authors,
        "",
        "Follow this and additional works at: https://repository.harbor.example/papers",
        "",
        "Recommended Citation",
    ]
    if twice:
        lines = [
            f"{line} {line}"
            if isinstance(line, str) and line
            else line
            if isinstance(line, str)
            else (f"{line[0]} {line[0]}", line[1])
            for line in lines
        ]
    return pdf(drawn([*lines, *reference, "Available at: https://repository.harbor.example/papers/12"]))


def test_a_cover_sheet_verifies_what_its_reference_and_its_other_lines_both_state() -> None:
    for raw in (cover(), cover(twice=True)):
        citation, _ = cited(raw)
        assert verified(citation) == EVERY_FIELD
        full = format_cite(citation, provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED).full_cite
        assert full.startswith(
            f'Quell and Asher 18 [Mara Quell and Tobin J. Asher; "{TITLE}"; '
            "Harbor Journal of International Law; 2018; "
        )


AUTHORS: Final = "Mara Quell & Tobin J. Asher"
TITLE: Final = "Silt Rises in the Harbor: A Study of Tides"


@pytest.mark.parametrize(
    ("raw", "in_doubt"),
    [
        pytest.param(cover(title=("Silt Rises in the Harbor",)), {"title"}, id="a subtitle in one alone"),
        pytest.param(cover(authors=("Mara Quell", "Ines Reed")), {"authors"}, id="another author"),
        pytest.param(cover(authors=("Mara Quell",)), {"authors"}, id="an author left out"),
        pytest.param(
            cover(authors=("Mara Quell", "Tobin J. Asher", "See next page for additional authors")),
            {"authors"},
            id="authors named elsewhere",
        ),
        pytest.param(cover(year="2017"), {"published_at"}, id="another year"),
        pytest.param(cover(year=""), {"published_at"}, id="a year in the reference alone"),
        pytest.param(cover(journal="Tidal Review"), {"publication"}, id="another journal"),
        pytest.param(
            cover(
                journal="Faculty Publications",
                reference=(f'{AUTHORS}, "{TITLE}"', "(Faculty Publications No. 45, 2018)."),
            ),
            {"publication"},
            id="a shelf of the repository is no publication",
        ),
    ],
)
def test_what_a_cover_states_once_or_in_two_ways_is_not_verified(raw: bytes, in_doubt: set[str]) -> None:
    citation, _ = cited(raw)
    assert verified(citation) == EVERY_FIELD - in_doubt


def test_a_cover_that_is_only_a_reference_gives_its_values_unverified() -> None:
    """The other kind of repository. Its journal, named in a sentence as well, is confirmed."""
    raw = pdf(
        drawn(
            [
                "This is a repository copy of a paper published in Harbor Review.",
                "",
                "Quell, M. (2018) Silt Rises in the Harbor. Harbor Review, 4 (2). pp. 32-34.",
                "",
                "URL for this paper: https://repository.harbor.example/papers/12",
            ]
        )
    )
    citation, _ = cited(raw)
    assert (citation.authors.value, citation.title.value) == (("Quell, M.",), "Silt Rises in the Harbor")
    assert citation.published_at.value is not None and citation.published_at.value.year == 2018
    assert verified(citation) == {"publication"}


def test_an_organization_on_a_cover_is_printed_in_its_own_order() -> None:
    """Whoever the file's properties name does not stand in for it."""
    name = "Department of Harbors, Tides and Silt"
    raw = cover(authors=(name,), reference=(f"{name}, {TITLE}, 52 Harbor J. Int'l L. 73 (2018)",))
    citation, _ = cited(raw)
    assert (citation.authors.value, citation.authors_are_organizations) == ((name,), True)
    assert verified(citation) == EVERY_FIELD
    full = format_cite(citation, provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED).full_cite
    assert f"[{name}; " in full


# One DOI on the first page ------------------------------------------------------------------------

TEXT: Final = [
    "The harbor was dredged each spring by a crew that kept a careful ledger of the silt.",
    "Nobody had asked what the silt would do when the crew no longer came to take it away.",
]


def paper(
    *extra: str,
    foot: str | None = None,
    small: str | None = None,
    title: str = "Silt Rises in the Harbor",
    by: str = "Mara Quell and Tobin Asher",
) -> bytes:
    """A journal's paper with no cover: `extra` after its text, `foot` in a footnote, and `small` in small
    type at the page's foot, where nothing says whether it is one."""
    lines = drawn([(title, 18.0), "", by, "", *TEXT, *extra])
    second = drawn(["The crew was paid by the ton, and the ledger was the only proof of what it took."])
    if foot is not None:
        lines.append(PiecedLine(("The ledger is kept", SetOff("1"), " in the town."), 72.0, 400.0, 11.0))
        lines.append(DrawnLine(f"1. {foot}", 72.0, 130.0, 8.0))
    if small is not None:
        lines.append(DrawnLine(small, 72.0, 100.0, 8.0))
    return pdf(lines, second)


def test_the_one_doi_on_page_one_verifies_the_cite_and_a_cited_works_does_not_count() -> None:
    for raw in (
        paper(f"https://doi.org/{DOI}", f"doi:{DOI}"),
        paper(f"doi:{DOI}", foot=f"Ridge Survey, doi:{CITED}."),
        paper(f"doi:{DOI}", "References", f"Reed, I. Tides. doi:{CITED}"),
        paper(f"doi:{DOI}", f"Ridge{CITED}"),
        paper(small=f"doi:{DOI}"),
    ):
        citation, asked = cited(raw, answer=(200, work()))
        assert (verified(citation), asked) == (EVERY_FIELD, 1)


@pytest.mark.parametrize(
    ("raw", "answer", "lookups"),
    [
        pytest.param(paper(f"doi:{DOI}", f"See doi:{CITED}"), work(), 0, id="two DOIs"),
        pytest.param(paper(foot=f"Ridge Survey, doi:{DOI}."), work(), 0, id="in a footnote"),
        pytest.param(paper(small=f"Ridge Survey, doi:{DOI}."), work(), 0, id="in what may be a footnote"),
        pytest.param(paper("References", f"Quell, M. Silt. doi:{DOI}"), work(), 0, id="in a reference list"),
        pytest.param(paper(f"doi:{DOI}"), work(title=["Silt Rises"]), 1, id="another title"),
        pytest.param(paper(f"doi:{DOI}", by="Ines Reed"), work(), 1, id="no surname on the page"),
        pytest.param(
            paper(f"doi:{DOI}", by="Ines Reed"),
            work(author=[{"given": "Ana", "family": "Harbor"}]),
            1,
            id="a surname in the title alone",
        ),
    ],
)
def test_a_doi_that_may_be_another_works_verifies_nothing(raw: bytes, answer: bytes, lookups: int) -> None:
    citation, asked = cited(raw, answer=(200, answer))
    assert (verified(citation), asked) == (set(), lookups)
    assert citation.publication.value is None


def test_the_page_is_not_asked_for_a_doi_when_its_address_says_what_the_paper_is() -> None:
    """The address's own DOI is the one lookup; a paper on arXiv is not its journal's version."""
    answer = (200, work(title=["Tides"]))
    by_its_address, asked = cited(
        paper(f"doi:{CITED}"), link=f"https://harbor.example/doi/{DOI}", answer=answer
    )
    assert (by_its_address.title.value, asked) == ("Tides", 1)
    on_arxiv, asked = cited(
        paper(f"doi:{DOI}"), link="https://arxiv.org/pdf/2403.98765", answer=(200, work())
    )
    assert (verified(on_arxiv), asked) == (set(), 0)


def test_a_lookup_that_fails_leaves_the_cite_as_it_was() -> None:
    with_a_doi, asked = cited(paper(f"doi:{DOI}"), answer=(503, b""))
    assert (with_a_doi, asked) == (cited(paper())[0], 1)


@pytest.mark.parametrize(
    ("changes", "in_doubt"),
    [
        pytest.param({}, set[str](), id="they agree"),
        pytest.param({"issued": {"date-parts": [[2017]]}}, {"published_at"}, id="the year"),
        pytest.param({"container-title": ["Tidal Review"]}, {"publication"}, id="the journal"),
        pytest.param({"author": [{"given": "Mara", "family": "Quell"}]}, {"authors"}, id="the authors"),
    ],
)
def test_what_the_cover_and_crossref_state_differently_is_not_verified(
    changes: dict[str, Any], in_doubt: set[str]
) -> None:
    answer = work(**{"title": [TITLE], "container-title": ["Harbor Journal of International Law"]} | changes)
    raw = cover(authors=("Mara Quell", "Tobin J. Asher", f"doi:{DOI}"))
    citation, asked = cited(raw, answer=(200, answer))
    assert (verified(citation), asked) == (EVERY_FIELD - in_doubt, 1)


def test_a_cover_that_names_only_some_authors_does_not_dispute_crossrefs() -> None:
    raw = cover(authors=("Mara Quell", "See next page for additional authors", f"doi:{DOI}"))
    citation, _ = cited(raw, answer=(200, work(title=[TITLE])))
    assert "authors" in verified(citation)


# Dates and properties -----------------------------------------------------------------------------

FOLDER: Final = "https://harbor.example/uploads/2021/06/Silt.pdf"
DAY_FOLDER: Final = "https://harbor.example/2021/06/03/Silt.pdf"


@pytest.mark.parametrize(
    ("lines", "link", "stated"),
    [
        pytest.param([], LINK, None, id="never the day the file was made"),
        pytest.param([], FOLDER, None, id="a folder whose year the page does not state"),
        pytest.param([], DAY_FOLDER, None, id="a day's folder whose year the page does not state"),
        pytest.param(["Copyright 2021 Harbor Press"], FOLDER, "2021-06", id="a folder whose year it states"),
        pytest.param(["Published May 2021"], FOLDER, "2021-05", id="the page's own date before the folder's"),
        pytest.param(["See harbor.example/uploads/2021/06/"], FOLDER, None, id="the year in an address"),
        pytest.param(["(5 March 2021)"], LINK, "2021-03-05", id="on its own line"),
        pytest.param(["Date: March 5,2021"], LINK, "2021-03-05", id="after a label"),
        pytest.param(["By Mara Quell   MARCH 2021"], LINK, "2021-03", id="at the byline's end"),
        pytest.param(["Harbor Institute | March 2021"], LINK, "2021-03", id="at the publisher's line's end"),
        pytest.param(["Policy Brief | March 2021"], LINK, "2021-03", id="behind a bar"),
        pytest.param(["No. 2021/03 March 2021"], LINK, "2021-03", id="after the issue's number"),
        pytest.param(["The crew left in March 2021"], LINK, None, id="in the text"),
        pytest.param(["Harbor Institute, 4-14 March 2021"], LINK, None, id="a meeting's days"),
        pytest.param(["Downloaded from Harbor University on 5 March 2021"], LINK, None, id="a download's"),
    ],
)
def test_a_pdfs_date_is_only_what_its_first_page_states(
    lines: list[str], link: str, stated: str | None
) -> None:
    published = cited(paper(*lines), link=link)[0]
    value = published.published_at.value
    shown = {"day": "%Y-%m-%d", "month": "%Y-%m", "year": "%Y"}[published.published_at_precision.value]
    assert (value.strftime(shown) if value is not None else None) == stated
    assert not published.published_at.verified


def test_a_date_in_a_footnote_is_not_the_papers() -> None:
    assert cited(paper(foot="Harbor Institute, March 2021"))[0].published_at.value is None
