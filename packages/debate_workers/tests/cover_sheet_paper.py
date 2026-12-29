"""A made-up paper behind a repository's cover sheet, and the repository answering for it (`v1-e09-t88`).

The paper, its authors, its journal and the repository are invented, and the PDF is drawn here. The cover
states the whole cite twice, once in its reference. The file's properties name who uploaded it, and when.
"""

from __future__ import annotations

from io import BytesIO
from typing import Final

import pypdf
from tests.fixtures.extraction.build_pdf_fixtures import DrawnLine, pdf_bytes
from tests.fixtures.http.cassettes import Cassette, Interaction, ReplayTransport

from .arxiv_paper import ALLOWS_ALL, PAPER_LINES

PAPER_LINK: Final = "https://repository.harbor.example/papers/2019/06/tides.pdf"
_ROBOTS: Final = "https://repository.harbor.example/robots.txt"
_COVER: Final = (
    ("Harbor Journal of Tides", 700.0, 11.0),
    ("2018", 660.0, 11.0),
    ("Counting Tides with Small Models", 620.0, 16.0),
    ("Mara Quell", 580.0, 11.0),
    ("Tobin Asher", 560.0, 11.0),
    ("Recommended Citation", 300.0, 11.0),
    ("Mara Quell & Tobin Asher, Counting Tides with Small Models, 52 Harbor J. Tides 73 (2018)", 285.0, 11.0),
)


def _paper() -> bytes:
    cover = [DrawnLine(text, 72.0, y, size) for text, y, size in _COVER]
    body = [DrawnLine(text, x, 700.0 - 14 * number, 10.0) for number, (text, x) in enumerate(PAPER_LINES)]
    writer = pypdf.PdfWriter(clone_from=pypdf.PdfReader(BytesIO(pdf_bytes([cover, body]))))
    writer.add_metadata({"/CreationDate": "D:20250816110735Z", "/Author": "Pat Typist"})
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def cover_sheet_transport() -> ReplayTransport:
    pages = (
        Interaction("GET", _ROBOTS, 200, (("content-type", "text/plain"),), ALLOWS_ALL, None),
        Interaction("GET", PAPER_LINK, 200, (("content-type", "application/pdf"),), _paper(), None),
    )
    return ReplayTransport([Cassette("repository", "paper", PAPER_LINK, "invented", pages)])
