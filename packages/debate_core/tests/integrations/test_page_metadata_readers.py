"""The page metadata readers: htmldate for web pages, pypdf for PDFs (v1-e09-t20, rulings Q4 and Q8).

* :class:`HtmlDateReader` asks htmldate for the page's original publication date, on the page already
  parsed, so nothing can be fetched: its fast search only, and no date after the day the page was
  retrieved. The date is a heuristic day whose `raw` names htmldate and its version.
* :class:`PdfMetadataReader` reads the document information's `/Title` and `/Author`, the dates the
  first page states (a day, or a month and year), and the month of `/CreationDate`, all heuristics.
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
from tests.fixtures.extraction.build_pdf_fixtures import DrawnLine, pdf_bytes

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


def test_a_pdfs_title_author_and_months_are_heuristic_candidates() -> None:
    raw = brief_pdf(
        ("Policy Brief | February 2022", "Defending the Harbor"),
        info={
            "/Title": "Defending the Harbor",
            "/Author": "Rafael Ortiz",
            "/CreationDate": "D:20220304110735-05'00'",
        },
    )
    found = read_pdf(raw)
    assert found.title == (Harvested("Defending the Harbor", HEURISTIC, "/Title Defending the Harbor"),)
    assert found.authors == (Harvested(("Rafael Ortiz",), HEURISTIC, "/Author Rafael Ortiz"),)
    # The first page's month comes first; the file's creation month after it.
    assert found.published_months == (
        Harvested(datetime(2022, 2, 1, tzinfo=UTC), HEURISTIC, "first page: February 2022"),
        Harvested(datetime(2022, 3, 1, tzinfo=UTC), HEURISTIC, "/CreationDate D:20220304110735-05'00'"),
    )
    assert found.published_at == ()


def test_a_whole_date_on_the_first_page_is_a_day() -> None:
    found = read_pdf(brief_pdf(("Issued February 3, 2022", "Defending the Harbor")))
    assert found.published_at == (
        Harvested(datetime(2022, 2, 3, tzinfo=UTC), HEURISTIC, "first page: February 3, 2022"),
    )
    assert found.published_months == ()


def test_only_the_first_page_is_read_for_dates() -> None:
    found = read_pdf(brief_pdf(("Defending the Harbor",), later_page=("Revised March 2023",)))
    assert found == CitationCandidates()


def test_a_creation_date_alone_is_a_month_and_never_a_day() -> None:
    found = read_pdf(brief_pdf(("Defending the Harbor",), info={"/CreationDate": "D:20220304110735Z"}))
    assert [(candidate.value, candidate.raw) for candidate in found.published_months] == [
        (datetime(2022, 3, 1, tzinfo=UTC), "/CreationDate D:20220304110735Z")
    ]
    assert found.published_at == ()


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
