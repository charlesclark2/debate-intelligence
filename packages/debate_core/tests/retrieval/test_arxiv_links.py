"""Which arXiv paper a URL opens (v1-e09-t41). Every address is invented; nothing is fetched."""

from __future__ import annotations

import pytest

from debate_core.retrieval.arxiv_abstract import ArxivLink, arxiv_link


@pytest.mark.parametrize(
    ("url", "paper"),
    [
        ("https://arxiv.org/abs/2403.98765", ArxivLink("2403.98765", is_abstract_page=True)),
        ("https://arxiv.org/html/2403.98765v2#S4", ArxivLink("2403.98765", 2)),
        ("https://www.arxiv.org/pdf/2403.98765v1.pdf", ArxivLink("2403.98765", 1)),
        ("https://export.arxiv.org/format/2403.98765", ArxivLink("2403.98765")),
        ("https://ar5iv.labs.arxiv.org/html/2403.98765", ArxivLink("2403.98765")),
        ("https://ar5iv.org/abs/2403.98765/", ArxivLink("2403.98765")),
        ("https://arxiv.org/abs/math.GT/0309136v3", ArxivLink("math/0309136", 3, is_abstract_page=True)),
        ("https://arxiv.org.papers.example/abs/2403.98765", None),
        ("https://notarxiv.org/abs/2403.98765", None),
        ("https://papers.example/read?u=arxiv.org/abs/2403.98765", None),
        ("https://arxiv.org/list/cs.CY/2403.98765", None),
        ("https://arxiv.org/abs/2403.98765/listing", None),
        ("https://arxiv.org/abs/2403.98765x9", None),
        ("https://arxiv.org/pdf/chapter-7", None),
    ],
)
def test_a_link_opens_an_arxiv_paper_only_on_arxivs_own_hosts_and_pages(
    url: str, paper: ArxivLink | None
) -> None:
    assert arxiv_link(url) == paper


def test_a_papers_abstract_page_keeps_the_version_its_link_named() -> None:
    assert ArxivLink("math/0309136", 3).abstract_url == "https://arxiv.org/abs/math/0309136v3"
    assert ArxivLink("2403.98765").abstract_url == "https://arxiv.org/abs/2403.98765"
