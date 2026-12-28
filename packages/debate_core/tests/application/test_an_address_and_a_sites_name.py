"""The marker on a page's address, and the site's name after its title (v1-e09-t72).

Every page is invented. Its title is "Silt Rises in the Harbor", and nothing in its metadata names the site.
"""

from __future__ import annotations

from typing import Final

import pytest
from tests.fixtures.citation.printed_page import TITLE, URL, cite, page, tag, typed

VERIFIED: Final = True
MARKED: Final = False
HEADER: Final = '<header><a href="/">Harbor News</a></header>'
COPYRIGHT: Final = "<footer>Copyright © 2026 Harbor News. All rights reserved.</footer>"


@pytest.mark.parametrize(
    ("marker", "kept"),
    [
        pytest.param("#webpage", "", id="a marker for typed data"),
        pytest.param("#", "", id="an empty one"),
        pytest.param("#!/silt", "#!/silt", id="an address inside an app"),
        pytest.param("#/silt", "#/silt", id="another such address"),
    ],
)
def test_the_cites_address_has_no_marker(marker: str, kept: str) -> None:
    citation = cite(page(head=typed(url=URL + marker)))
    assert (citation.canonical_url.value, citation.canonical_url.verified) == (URL + kept, VERIFIED)


@pytest.mark.parametrize(
    ("title_element", "around", "publication", "verified"),
    [
        pytest.param(f"{TITLE} | Harbor News", HEADER, "Harbor News", VERIFIED, id="its header says so"),
        pytest.param(
            f"{TITLE} - Harbor News", COPYRIGHT, "Harbor News", VERIFIED, id="its copyright line does"
        ),
        pytest.param(f"{TITLE} • Harbor News", HEADER, "Harbor News", VERIFIED, id="after a dot"),
        pytest.param(f"{TITLE} | Harbor News", "", "Harbor News", MARKED, id="nothing else does"),
        pytest.param(
            f"{TITLE} | Port City | Harbor News", "", "Harbor News", MARKED, id="only the last counts"
        ),
        pytest.param(
            f"{TITLE} | Harbor News | Port City", HEADER, "Port City", MARKED, id="the last is another"
        ),
        pytest.param(f"{TITLE} | Opinion", "", None, MARKED, id="a kind of article"),
        pytest.param(f"{TITLE} | Mara Quell", "", None, MARKED, id="its author"),
        pytest.param(TITLE, HEADER, None, MARKED, id="no name after the title"),
    ],
)
def test_the_name_after_the_title_is_the_publication(
    title_element: str, around: str, publication: str | None, verified: bool
) -> None:
    header = around if around == HEADER else ""
    footer = around if around == COPYRIGHT else ""
    raw = page(footer=footer, site="", title_element=title_element, head=tag("author", "Mara Quell"))
    raw = raw.replace(b"<main>", f"{header}<main>".encode())
    citation = cite(raw)
    assert (citation.publication.value, citation.publication.verified) == (publication, verified)


def test_a_sites_name_comes_off_the_title_even_as_a_guess() -> None:
    raw = page(site="", title_element=f"{TITLE} | Harbor News").replace(b'property="og:title"', b'name="x"')
    citation = cite(raw)
    assert (citation.title.value, citation.publication.value) == (TITLE, "Harbor News")


def test_a_publication_the_page_states_wins_over_the_name_after_its_title() -> None:
    raw = page(footer=COPYRIGHT, site="Tidewater Review", title_element=f"{TITLE} | Harbor News")
    citation = cite(raw)
    assert citation.publication.value == "Tidewater Review"
