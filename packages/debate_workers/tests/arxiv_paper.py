"""A made-up arXiv paper: its PDF, its abstract page, and arXiv answering for both (`v1-e42-t33`).

The paper, its authors and its sentences are invented, and the PDF is drawn here. The PDF states a cite no
rule can confirm: it has no title or author property and no date. The abstract page carries the markup
arXiv's carry, as `packages/debate_core/tests/application/test_arxiv_cites.py` does.
"""

from __future__ import annotations

from typing import Final

from tests.fixtures.extraction.build_pdf_fixtures import DrawnLine, pdf_bytes
from tests.fixtures.http.cassettes import Cassette, Interaction, ReplayTransport

PDF_LINK: Final = "https://arxiv.org/pdf/2403.98765v2"
AR5IV_LINK: Final = "https://ar5iv.labs.arxiv.org/pdf/2403.98765v2"
ABSTRACT: Final = "https://arxiv.org/abs/2403.98765v2"
ROBOTS: Final = "https://arxiv.org/robots.txt"
AR5IV_ROBOTS: Final = "https://ar5iv.labs.arxiv.org/robots.txt"
ALLOWS_ALL: Final = b"User-agent: *\nAllow: /\n"

PAPER_LINES: Final = (
    ("Counting Tides with Small Models", 72.0),
    ("Nine harbors kept a tide gauge for a year, and each one was read by hand at", 90.0),
    ("dawn and again at dusk by a person who wrote the height in a ledger.", 72.0),
    ("Small models counted the tides of nine harbors as well as the gauges did, and", 90.0),
    ("they cost a tenth as much to run for the whole of the trial.", 72.0),
    ("The two counts were compared each month by a person who had not seen either", 90.0),
    ("one before, and no month gave a difference larger than a hand's width.", 72.0),
    ("A harbor that cannot pay for a gauge can pay for a small model, and the paper", 90.0),
    ("gives the cost of both for a harbor of each size that took part in the trial.", 72.0),
)

PAPER_PDF: Final = pdf_bytes(
    [tuple(DrawnLine(text, x, 700.0 - 14 * number, 10.0) for number, (text, x) in enumerate(PAPER_LINES))]
)


def abstract_page(paper: str = "2403.98765") -> bytes:
    return f"""<!DOCTYPE html><html><head><title>[{paper}] Counting Tides with Small Models</title>
<meta name="citation_title" content="Counting Tides with Small Models" />
<meta name="citation_author" content="Quell, Mara" /><meta name="citation_author" content="Asher, Tobin" />
<meta name="citation_online_date" content="2025/09/09" />
<meta name="citation_arxiv_id" content="{paper}" /></head><body><h2>Submission history</h2>
<strong><a href="/abs/{paper}v1">[v1]</a></strong> Mon, 4 Mar 2024 23:59:01 UTC (88 KB)<br/>
<strong>[v2]</strong> Tue, 9 Sep 2025 08:00:00 UTC (91 KB)</body></html>""".encode()


def arxiv_pages(
    *, status: int = 200, page: bytes | None = None, robots: bytes = ALLOWS_ALL
) -> tuple[Interaction, ...]:
    """What arXiv and ar5iv answer: the abstract page is `page`, sent with `status`."""
    text, html, pdf = (
        (("content-type", kind),) for kind in ("text/plain", "text/html; charset=utf-8", "application/pdf")
    )
    return (
        Interaction("GET", ROBOTS, 200, text, robots, None),
        Interaction("GET", AR5IV_ROBOTS, 200, text, ALLOWS_ALL, None),
        Interaction("GET", PDF_LINK, 200, pdf, PAPER_PDF, None),
        Interaction("GET", AR5IV_LINK, 200, pdf, PAPER_PDF, None),
        Interaction("GET", ABSTRACT, status, html, abstract_page() if page is None else page, None),
    )


def arxiv_transport(*interactions: Interaction) -> ReplayTransport:
    return ReplayTransport(
        [Cassette("arxiv", "preprint", PDF_LINK, "invented", interactions or arxiv_pages())]
    )
