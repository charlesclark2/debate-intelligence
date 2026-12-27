"""Made-up journal pages that show their article as a PDF, or do not (v1-e09-t70).

Every journal, name, title, address and sentence here is invented. Each page is written the way a kind of
site writes its own: a frame with the PDF in it, the site's help on opening one, an abstract, or a whole
short article.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "ABSTRACT",
    "DECLARES_A_PDF",
    "HELP",
    "PDF_ADDRESS",
    "SHORT_ABSTRACT",
    "SHORT_ARTICLE",
    "TITLE",
    "VIEWER",
    "article_page",
    "in_paragraphs",
    "viewer_holding",
]

PDF_ADDRESS: Final = "https://www.meadow-studies.example/article/download/12/34"
TITLE: Final = "Ferries and Bread in a Frozen Town"

DECLARES_A_PDF: Final = f'<meta name="citation_pdf_url" content="{PDF_ADDRESS}">'

HELP: Final = (
    "<p>The PDF file you chose should open here if your web browser has a PDF reader plug-in. If you would "
    "like to know more about how to print, save and work with PDF files, our library keeps a helpful list of "
    "questions about PDFs.</p>"
    "<p>You can also download the PDF file to your computer, and open it there with a PDF reader. To "
    "download the PDF, click the Download link above, and choose a folder you will find again. If nothing "
    "opens, check the settings of your browser or install a newer plug-in.</p>"
    "<h3>Refbacks</h3><ul><li>There are currently no refbacks for this article.</li></ul>"
)
"""A site's own words about its PDFs: over 500 characters, and none of them an article's."""


def viewer_holding(inside: str = "") -> str:
    """The common journal viewer: its page's address holds the PDF's, percent-encoded, with no ".pdf"."""
    file = "https%3A%2F%2Fwww.meadow-studies.example%2Farticle%2Fdownload%2F12%2F34"
    return f'<iframe src="/plugins/reader/web/viewer.html?file={file}" height="600">{inside}</iframe>'


VIEWER: Final = viewer_holding()

_SENTENCES: Final = (
    "The town ferry stopped running in the winter of the long frost, and the two halves of the village "
    "learned to live apart.",
    "Bakers on the north bank began to sell to the south bank by sled, and the price of bread rose by a "
    "third within a month.",
    "The council met in the school hall and voted to rebuild the pier before spring, though nobody could "
    "say who would pay for it.",
    "When the ice broke, the first boat carried only letters, and people stood on both banks to read them "
    "aloud.",
    "What the winter showed is that a crossing is not a luxury, because a market that cannot be reached is "
    "not a market.",
)

SHORT_ABSTRACT: Final = " ".join(_SENTENCES[:3])
"""367 characters: an abstract under the minimum for an article, which is 500."""
ABSTRACT: Final = " ".join(_SENTENCES)
"""591 characters: an abstract over the minimum."""
SHORT_ARTICLE: Final = " ".join(_SENTENCES[:4]) + " It was a hard winter for them."
"""506 characters: a whole article just over the minimum."""


def in_paragraphs(text: str) -> str:
    """`text`, two sentences to a paragraph."""
    sentences = [sentence + "." for sentence in text.rstrip(".").split(". ")]
    pairs = [" ".join(sentences[at : at + 2]) for at in range(0, len(sentences), 2)]
    return "".join(f"<p>{pair}</p>" for pair in pairs)


def article_page(body: str, *, head: str = "") -> bytes:
    """A made-up journal's page, with its menu and footer, around `body`."""
    return (
        f"<!DOCTYPE html><html><head><title>{TITLE} | Meadow Studies</title>{head}</head><body>"
        '<header><h1>Meadow Studies</h1><ul><li><a href="/">Home</a></li><li><a href="/issues">Archives</a>'
        f'</li></ul></header><div id="content"><h2>{TITLE}</h2>{body}</div>'
        "<footer><p>ISSN 0000-0000</p></footer></body></html>"
    ).encode()
