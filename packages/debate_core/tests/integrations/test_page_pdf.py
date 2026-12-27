"""A page that shows its article as a PDF is refused, and one that holds its article is not (v1-e09-t70).

The extractor and the access classifier are the real ones, at their production settings, over made-up pages
(`tests/fixtures/pdf_pages/journal_pages.py`). What is refused here is refused for `cut`, `find`, the
automatic cuts and the web's worker, because ArticleService is the only caller of both.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

import pytest
from tests.fixtures.pdf_pages.journal_pages import (
    ABSTRACT,
    DECLARES_A_PDF,
    HELP,
    PDF_ADDRESS,
    SHORT_ABSTRACT,
    SHORT_ARTICLE,
    TITLE,
    VIEWER,
    article_page,
    in_paragraphs,
    viewer_holding,
)

from debate_core.domain import AccessStatus
from debate_core.integrations.html_extractor import TrafilaturaExtractor
from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.retrieval.access import AccessClassifier, AccessDecision
from debate_core.retrieval.extraction import ExtractedContent, ExtractionError
from debate_core.retrieval.fetch_types import FetchResult

FIXTURES: Final = Path(__file__).resolve().parents[4] / "tests" / "fixtures"
URL: Final = "https://www.meadow-studies.example/article/view/12"
REFUSED: Final = (
    "This page shows its article as a PDF, so there is no article text here to cut. Open the PDF and run "
    "`cut` again with the PDF's own link."
)


def fetched(body: bytes, *, status_code: int = 200) -> FetchResult:
    return FetchResult(
        requested_url=URL,
        final_url=URL,
        status_code=status_code,
        content_type="text/html; charset=utf-8",
        body=body,
        elapsed_ms=1.0,
        fetched_at=datetime(2026, 12, 27, 12, 0, tzinfo=UTC),
    )


def read(body: bytes) -> ExtractedContent:
    return TrafilaturaExtractor().extract(fetched(body))


def judged(body: bytes) -> AccessDecision:
    page = fetched(body)
    try:
        extraction: ExtractedContent | ExtractionError = TrafilaturaExtractor().extract(page)
    except ExtractionError as refusal:
        extraction = refusal
    return AccessClassifier().classify(page, extraction)


OBJECT: Final = f'<object type="application/pdf" data="/article/viewFile/12/34">{HELP}</object>'
STRUCTURED: Final = (
    '<script type="application/ld+json">{"@type": "ScholarlyArticle", "encoding": {"@type": "MediaObject", '
    f'"encodingFormat": "application/pdf", "contentUrl": "{PDF_ADDRESS}"}}}}</script>'
)
NO_ARTICLE: Final = {
    "help inside an object": article_page(OBJECT),
    "help inside a viewer's frame": article_page(viewer_holding(HELP)),
    "help beside a viewer": article_page(VIEWER + HELP),
    "help beside a PDF the page only declares": article_page(HELP, head=DECLARES_A_PDF),
    "help beside a PDF its structured data names": article_page(HELP, head=STRUCTURED),
    "help beside a PDF a link element names": article_page(
        HELP, head='<link rel="alternate" type="application/pdf" href="/article/download/12/34">'
    ),
    "a viewer and nothing else": article_page(VIEWER),
    "a short abstract, a viewer and help": article_page(in_paragraphs(SHORT_ABSTRACT) + VIEWER + HELP),
    "a short abstract in plain text": article_page(f"<div>{SHORT_ABSTRACT}</div>{VIEWER}{HELP}"),
}


@pytest.mark.parametrize("name", list(NO_ARTICLE))
def test_a_page_that_holds_only_its_sites_words_about_a_pdf_is_refused_with_the_pdf_reason(name: str) -> None:
    decision = judged(NO_ARTICLE[name])

    assert (decision.status, decision.reason) == (AccessStatus.ERROR, REFUSED)
    assert decision.evidence.article_in_pdf


HEADINGS: Final = "".join(
    f"<h3>What the {part} winter showed</h3><p>{sentence}.</p>"
    for part, sentence in zip(
        ("first", "second", "third", "fourth", "fifth"), ABSTRACT.rstrip(".").split(". "), strict=True
    )
)
ABOUT_BROWSERS: Final = (
    "<p>Your browser is the newest shop in town, and the bakers of the north bank were slow to see it.</p>"
)
A_LINK: Final = '<p><a href="/files/ferries.pdf">Download a PDF copy</a></p>'
WHOLE: Final = {
    "just over the minimum": article_page(in_paragraphs(SHORT_ARTICLE)),
    "the same with a link to a PDF copy": article_page(in_paragraphs(SHORT_ARTICLE) + A_LINK),
    "the same declaring a PDF": article_page(in_paragraphs(SHORT_ARTICLE) + A_LINK, head=DECLARES_A_PDF),
    "the same beside a viewer": article_page(in_paragraphs(SHORT_ARTICLE) + VIEWER),
    "little text under many headings": article_page(HEADINGS, head=DECLARES_A_PDF),
    "help with no PDF shown or declared": article_page(HELP + A_LINK),
}


@pytest.mark.parametrize("name", list(WHOLE))
def test_a_page_that_holds_its_article_is_read_however_short_and_whatever_pdf_it_offers(name: str) -> None:
    assert judged(WHOLE[name]).status is AccessStatus.ACCESSIBLE


@pytest.mark.parametrize(
    "abstract", [in_paragraphs(ABSTRACT), f"<div>{ABSTRACT}</div>"], ids=["paragraphs", "plain text"]
)
@pytest.mark.parametrize(
    "shown", [viewer_holding(HELP), VIEWER + HELP, OBJECT], ids=["in", "beside", "object"]
)
def test_an_abstract_beside_a_pdf_is_kept_whole_with_none_of_the_sites_help(
    abstract: str, shown: str
) -> None:
    body = article_page(f"{abstract}{shown}")

    assert judged(body).status is AccessStatus.ACCESSIBLE
    assert read(body).text.split() == [*TITLE.split(), *ABSTRACT.split()]


def test_an_articles_own_sentence_on_browsers_is_not_help_unless_it_stands_with_help() -> None:
    body = article_page(in_paragraphs(SHORT_ARTICLE) + ABOUT_BROWSERS, head=DECLARES_A_PDF)

    assert "Your browser is the newest shop in town" in read(body).text


PAYWALLED: Final = '<div class="paywall"><p>Subscribe to continue reading.</p></div>'
DECLARES_ITS_LENGTH: Final = (
    '<script type="application/ld+json">{"@type": "NewsArticle", "wordCount": 4000}</script>'
)
NOT_FREE: Final = (
    '<script type="application/ld+json">{"@type": "NewsArticle", "isAccessibleForFree": false}</script>'
)


@pytest.mark.parametrize(
    ("body", "status_code", "status"),
    [
        (article_page(OBJECT + PAYWALLED), 200, AccessStatus.PAYWALLED),
        (article_page(OBJECT, head=NOT_FREE), 200, AccessStatus.PAYWALLED),
        (article_page(OBJECT, head=DECLARES_ITS_LENGTH), 200, AccessStatus.PAYWALLED),
        (article_page(OBJECT + '<div id="px-captcha"></div>'), 200, AccessStatus.BLOCKED),
        (article_page(OBJECT), 500, AccessStatus.ERROR),
    ],
    ids=["paywall", "says it is not free", "declares its length", "robot check", "http error"],
)
def test_a_page_with_another_reason_keeps_that_reason(
    body: bytes, status_code: int, status: AccessStatus
) -> None:
    page = fetched(body, status_code=status_code)
    try:
        extraction: ExtractedContent | ExtractionError = TrafilaturaExtractor().extract(page)
    except ExtractionError as refusal:
        extraction = refusal

    decision = AccessClassifier().classify(page, extraction)

    assert decision.status is status
    assert decision.reason != REFUSED
    assert not decision.evidence.article_in_pdf


@pytest.mark.parametrize(
    ("head", "address"),
    [
        (DECLARES_A_PDF, PDF_ADDRESS),
        ('<meta name="citation_pdf_url" content="/article/download/12/34">', PDF_ADDRESS),
        (STRUCTURED, PDF_ADDRESS),
        ('<meta name="citation_pdf_url" content="javascript:open(1)">', None),
        ('<meta name="citation_pdf_url" content="https://someone:secret@host.example/a">', None),
        ("", None),
    ],
    ids=["declared", "relative", "structured data", "not a web address", "holds a password", "only shown"],
)
def test_the_pdfs_address_is_the_one_the_page_declares_and_no_other(head: str, address: str | None) -> None:
    pdf = read(article_page(VIEWER, head=head)).article_pdf

    assert pdf is not None
    assert pdf.address == address


HTML_3_TEXTS: Final = {
    "access/challenge-page.html": "a5d2cb1aee64e229",
    "access/metered-paywall.html": "e5802303ae430683",
    "access/not-found.html": "2819c1578cf248c9",
    "access/open-article.html": "3a471a192de4939d",
    "access/registration-wall.html": "694c91fe9872666d",
    "access/truncated-teaser.html": "15da53214060ad1c",
    "citation/journal-article-landing.html": "4cb312b7847eec7f",
    "citation/organization-report.html": "b5ad15fcf7705410",
    "extraction/gov-press-release.html": "b5ad15fcf7705410",
    "extraction/news-article.html": "cce24f3359656a1f",
    "extraction/think-tank-report.html": "3f4dda8c51d163dd",
}
"""Each stored fixture page's text under html-3, as its SHA-256 begins, taken before html-4 was written."""


def test_every_stored_fixture_pages_text_is_the_one_html_3_gave() -> None:
    texts = {
        name: hashlib.sha256(read((FIXTURES / name).read_bytes()).text.encode()).hexdigest()[:16]
        for name in HTML_3_TEXTS
    }

    assert texts == HTML_3_TEXTS


def test_a_page_with_no_pdf_keeps_its_help_text_as_html_3_did() -> None:
    assert "download the PDF file to your computer" in read(WHOLE["help with no PDF shown or declared"]).text


# --------------------------------------------------------------------------------------------
# The note on a card cut from a short text
# --------------------------------------------------------------------------------------------


def noted(body: bytes) -> bool:
    text = read(body).text
    check = PageTextPassageCheck().check(body, content_type="text/html", text=text, start=0, end=len(text))
    return check.may_be_only_an_abstract and check.counted().may_be_only_an_abstract


LONG_ABSTRACT: Final = " ".join([ABSTRACT] * 5)
LONG_ARTICLE: Final = in_paragraphs(LONG_ABSTRACT)


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (article_page(in_paragraphs(ABSTRACT) + VIEWER), True),
        (
            article_page(f'<div class="article-abstract"><p>{LONG_ABSTRACT}</p></div>', head=DECLARES_A_PDF),
            True,
        ),
        (article_page(in_paragraphs(ABSTRACT)), False),
        (article_page(LONG_ARTICLE, head=DECLARES_A_PDF), False),
        (
            article_page(
                f'<div class="abstract"><p>{ABSTRACT}</p></div>{LONG_ARTICLE}{LONG_ARTICLE}',
                head=DECLARES_A_PDF,
            ),
            False,
        ),
        (
            article_page(f'<div class="abstract-and-text">{LONG_ARTICLE * 3}</div>', head=DECLARES_A_PDF),
            False,
        ),
    ],
    ids=[
        "short, beside a PDF",
        "a long abstract by its markup",
        "short, with no PDF",
        "longer than an abstract",
        "a whole article with an abstract",
        "a whole article in a box named for its abstract",
    ],
)
def test_a_card_from_a_short_text_beside_a_pdf_may_be_only_an_abstract(body: bytes, expected: bool) -> None:
    assert noted(body) is expected
