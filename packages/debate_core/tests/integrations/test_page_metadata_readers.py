"""The page metadata readers: htmldate for web pages, pypdf for PDFs (v1-e09-t20, rulings Q4 and Q8).

* :class:`HtmlDateReader` asks htmldate for the page's original publication date, on the page already
  parsed, so nothing can be fetched: its fast search only, and no date after the day the page was
  retrieved. The date is a heuristic day whose `raw` names htmldate and its version.
* :class:`PdfMetadataReader` reads the document information's `/Title` and `/Author` and the dates the
  first page states (a day, or a month and year), all heuristics. What a cover sheet or a DOI on that page
  verifies is `test_pdf_cites_from_the_first_page.py`'s.
* :class:`PageMetadata` sends a page to the reader for its kind, a PDF by its bytes whatever its
  content type says, and answers nothing for any other kind.

No reader raises: a page it cannot read gives no candidate. Every page here is invented.
"""

from __future__ import annotations

from datetime import UTC, datetime
from importlib.metadata import version
from io import BytesIO
from typing import Final

import pypdf
import pytest
from tests.fixtures.extraction.build_pdf_fixtures import DrawnLine, pdf_bytes, with_joined_letters

from debate_core.application.ports.page_metadata import PageMetadataReader
from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.html_extractor import HtmlDateReader
from debate_core.integrations.page_metadata import PageMetadata
from debate_core.integrations.pdf_extractor import PdfMetadataReader
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested

HEURISTIC: Final = CitationFieldSource.HEURISTIC
URL: Final = "https://tidewater.example/briefs/harbor-dredging"
RETRIEVED_AT: Final = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
HTMLDATE: Final = f"htmldate {version('htmldate')}"


def html_page(body: str, head: str = "") -> bytes:
    return (
        f"<html><head><title>Harbor</title>{head}</head><body><h1>Harbor</h1>{body}"
        "<p>Silt is rising in the harbor channel this year.</p></body></html>"
    ).encode()


def read_html(raw: bytes, content_type: str | None = "text/html; charset=utf-8") -> CitationCandidates:
    return HtmlDateReader().read(raw, content_type=content_type, retrieved_url=URL, retrieved_at=RETRIEVED_AT)


def test_each_reader_is_a_page_metadata_reader() -> None:
    for reader in (HtmlDateReader(), PdfMetadataReader(), PageMetadata()):
        assert isinstance(reader, PageMetadataReader)


def test_htmldate_finds_a_date_the_harvester_does_not_read() -> None:
    found = read_html(html_page('<div class="post-date">January 16, 2024</div>'))
    assert found == CitationCandidates(
        published_at=(Harvested(datetime(2024, 1, 16, tzinfo=UTC), HEURISTIC, f"{HTMLDATE}: 2024-01-16"),)
    )


def test_no_date_after_the_retrieval_day_is_taken() -> None:
    assert read_html(html_page('<div class="post-date">November 21, 2026</div>')) == CitationCandidates()
    on_the_day = read_html(html_page('<div class="post-date">November 20, 2026</div>'))
    assert [candidate.value for candidate in on_the_day.published_at] == [datetime(2026, 11, 20, tzinfo=UTC)]


def test_a_page_that_states_no_date_gives_none() -> None:
    assert read_html(html_page("<p>Published some time ago.</p>")) == CitationCandidates()


REFERENCES: Final = (
    '<section class="ltx_bibliography"><h2>References</h2><ul><li>Tidal atlas. '
    '<time datetime="2025-02-05">Accessed: 2025-02-05</time></li></ul></section>'
)


@pytest.mark.parametrize(
    ("body", "days"),
    [
        pytest.param(REFERENCES, [], id="only the reference list states a date"),
        pytest.param(
            '<div class="post-date">January 16, 2024</div>' + REFERENCES,
            [datetime(2024, 1, 16, tzinfo=UTC)],
            id="the page states its own",
        ),
    ],
)
def test_a_date_in_a_reference_list_is_never_the_pages(body: str, days: list[datetime]) -> None:
    assert [candidate.value for candidate in read_html(html_page(body)).published_at] == days


def test_a_page_that_is_only_a_url_is_parsed_never_fetched() -> None:
    # htmldate fetches a string that starts with "http"; the reader hands it a parsed tree instead.
    assert read_html(b"https://tidewater.example/2024/01/16/harbor") == CitationCandidates()


@pytest.mark.parametrize(
    ("raw", "content_type"),
    [
        (b"\xff\xfe\xfa not utf-8 <html>", "text/html; charset=utf-8"),
        (b"", "text/html"),
        (b"%PDF-1.4 a pdf, not a page", "application/pdf"),
    ],
)
def test_a_page_htmldate_cannot_read_gives_nothing_and_never_raises(raw: bytes, content_type: str) -> None:
    assert read_html(raw, content_type) == CitationCandidates()


def brief_pdf(
    first_page: tuple[str, ...],
    *,
    later_page: tuple[str, ...] = (),
    info: dict[str, str] | None = None,
) -> bytes:
    pages = [
        tuple(DrawnLine(text, 72.0, 700.0 - 20 * number, 11.0) for number, text in enumerate(first_page))
    ]
    if later_page:
        pages.append(
            tuple(DrawnLine(text, 72.0, 700.0 - 20 * number, 11.0) for number, text in enumerate(later_page))
        )
    drawn = pdf_bytes(pages)
    if info is None:
        return drawn
    writer = pypdf.PdfWriter(clone_from=pypdf.PdfReader(BytesIO(drawn)))
    writer.add_metadata(info)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def read_pdf(raw: bytes) -> CitationCandidates:
    return PdfMetadataReader().read(
        raw, content_type="application/pdf", retrieved_url=URL, retrieved_at=RETRIEVED_AT
    )


def test_a_pdfs_title_author_and_month_are_heuristic_candidates() -> None:
    raw = brief_pdf(
        ("Policy Brief | February 2022", "Defending the Harbor", "Rafael Ortiz, Harbor Program"),
        info={
            "/Title": "Defending the Harbor",
            "/Author": "Rafael Ortiz",
            "/CreationDate": "D:20220304110735-05'00'",
        },
    )
    found = read_pdf(raw)
    assert found.title == (Harvested("Defending the Harbor", HEURISTIC, "/Title Defending the Harbor"),)
    assert found.authors == (Harvested(("Rafael Ortiz",), HEURISTIC, "/Author Rafael Ortiz"),)
    # The month the file was made in is not among them, so `cite.choose` is never offered it (v1-e09-t88).
    assert found.published_months == (
        Harvested(datetime(2022, 2, 1, tzinfo=UTC), HEURISTIC, "first page: February 2022"),
    )
    assert found.published_at == ()


def test_a_whole_date_on_the_first_page_is_a_day() -> None:
    found = read_pdf(brief_pdf(("Issued February 3, 2022", "Defending the Harbor")))
    assert found.published_at == (
        Harvested(datetime(2022, 2, 3, tzinfo=UTC), HEURISTIC, "first page: February 3, 2022"),
    )
    assert found.published_months == ()


def cover_pdf(lines: tuple[tuple[str, float], ...], info: dict[str, str] | None = None) -> bytes:
    """A PDF whose first page is `lines`, each at its type size."""
    drawn = pdf_bytes(
        [tuple(DrawnLine(text, 72.0, 700.0 - 60 * n, size) for n, (text, size) in enumerate(lines))]
    )
    if info is None:
        return drawn
    writer = pypdf.PdfWriter(clone_from=pypdf.PdfReader(BytesIO(drawn)))
    writer.add_metadata(info)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def test_a_reports_title_and_authors_are_read_from_its_cover_above_the_files_properties() -> None:
    """v1-e09-t41. The month is in capitals on the authors' line."""
    raw = cover_pdf(
        (
            ("Defending", 40),
            ("the Harbor", 40),
            ("By Mara Quell, Tobin Asher, and Ines Reed, Senior Fellows MARCH 2026", 12),
            ("Silt is rising in the harbor channel.", 11),
        ),
        info={"/Title": "Microsoft Word - draft7.docx"},
    )
    found = read_pdf(raw)
    assert [(c.value, c.source) for c in found.title] == [("Defending the Harbor", HEURISTIC)]
    assert [(c.value, c.source) for c in found.authors] == [
        (("Mara Quell", "Tobin Asher", "Ines Reed"), HEURISTIC)
    ]
    assert [c.value for c in found.published_months] == [datetime(2026, 3, 1, tzinfo=UTC)]


def test_joined_letters_are_plain_in_a_pdfs_title_and_authors() -> None:
    lines = [
        DrawnLine("De{ning the Harbor", 72.0, 700.0, 40.0),
        DrawnLine("By Mara Gri|n and Tobin Asher", 72.0, 640.0, 12.0),
        DrawnLine("Silt is rising in the harbor channel.", 72.0, 600.0, 11.0),
    ]
    found = read_pdf(with_joined_letters(pdf_bytes([lines])))
    assert [one.value for one in found.title] == ["Defining the Harbor"]
    assert [one.value for one in found.authors] == [("Mara Griffin", "Tobin Asher")]


def test_a_files_author_the_first_page_does_not_name_is_not_an_author() -> None:
    raw = cover_pdf((("Defending the Harbor", 11),), info={"/Author": "Typist, Pat"})
    assert read_pdf(raw).authors == ()


@pytest.mark.parametrize(
    ("author", "expected"),
    [
        pytest.param("Mara Quell and Tobin Asher", ("Mara Quell", "Tobin Asher"), id="and"),
        pytest.param("Mara Quell, Tobin Asher", ("Mara Quell", "Tobin Asher"), id="a comma"),
        pytest.param("Quell, Mara", ("Quell, Mara",), id="one name, the surname first"),
        pytest.param("Mara Quell, Harbor Institute", ("Mara Quell, Harbor Institute",), id="an institution"),
        pytest.param("Mara Quell and Pat Typist", ("Mara Quell",), id="one the first page does not name"),
        pytest.param("Mara Quell/HARBOR", ("Mara Quell",), id="an institution after a slash"),
        pytest.param("Mara Quell/Tobin Asher", ("Mara Quell", "Tobin Asher"), id="a person after a slash"),
    ],
)
def test_two_people_in_a_files_author_are_two_authors(author: str, expected: tuple[str, ...]) -> None:
    raw = cover_pdf(
        (("Defending the Harbor", 11), ("Mara Quell, Harbor Institute, with Tobin Asher.", 11)),
        info={"/Author": author},
    )
    assert [found.value for found in read_pdf(raw).authors] == [expected]


@pytest.mark.parametrize(
    ("lines", "info", "titles"),
    [
        pytest.param(
            (("Governing Board", 30), ("Defending the Harbor", 20), ("By contrast the harbor silts.", 11)),
            {"/Title": "Defending the Harbor"},
            ["Defending the Harbor"],
            id="large type with no authors under it does not replace /Title",
        ),
        pytest.param(
            (("Defending the Harbor", 24), ("Silt is rising.", 11)),
            None,
            ["Defending the Harbor"],
            id="large type stands in for a missing /Title",
        ),
        pytest.param(
            (("Defending the Harbor", 24), ("Silt is rising.", 11)),
            {"/Title": "Harbor_final 2.indd"},
            ["Defending the Harbor"],
            id="large type stands in for a file's name",
        ),
        pytest.param((("Defending the Harbor", 12), ("Silt is rising.", 11)), None, [], id="type too small"),
        pytest.param((("Harbor", 24), ("Silt is rising.", 11)), None, [], id="one word"),
    ],
)
def test_large_type_is_a_title_only_where_it_can_be_trusted(
    lines: tuple[tuple[str, float], ...], info: dict[str, str] | None, titles: list[str]
) -> None:
    assert [candidate.value for candidate in read_pdf(cover_pdf(lines, info)).title] == titles


def test_a_first_page_date_someone_accessed_a_source_is_no_date() -> None:
    found = read_pdf(brief_pdf(("Tidal atlas, accessed February 3, 2022",)))
    assert (found.published_at, found.published_months) == ((), ())


def test_only_the_first_page_is_read_for_dates() -> None:
    found = read_pdf(brief_pdf(("Defending the Harbor",), later_page=("Revised March 2023",)))
    assert found == CitationCandidates()


@pytest.mark.parametrize("raw", [b"%PDF-1.4 cut short", b"", b"<html>not a pdf</html>"])
def test_a_pdf_pypdf_cannot_read_gives_nothing_and_never_raises(raw: bytes) -> None:
    assert read_pdf(raw) == CitationCandidates()


def test_page_metadata_sends_each_kind_to_its_reader() -> None:
    reader = PageMetadata()
    page = html_page('<div class="post-date">January 16, 2024</div>')
    pdf = brief_pdf(("Policy Brief | February 2022",))
    as_page = reader.read(page, content_type="text/html", retrieved_url=URL, retrieved_at=RETRIEVED_AT)
    assert [candidate.raw for candidate in as_page.published_at] == [f"{HTMLDATE}: 2024-01-16"]
    # A PDF is read as one by its bytes, whatever the content type says.
    as_pdf = reader.read(
        pdf, content_type="application/octet-stream", retrieved_url=URL, retrieved_at=RETRIEVED_AT
    )
    assert [candidate.raw for candidate in as_pdf.published_months] == ["first page: February 2022"]
    plain = reader.read(
        b"January 16, 2024", content_type="text/plain", retrieved_url=URL, retrieved_at=RETRIEVED_AT
    )
    assert plain == CitationCandidates()
