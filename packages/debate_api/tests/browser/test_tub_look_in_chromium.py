"""The tub's look in Chromium (`v1-e39-t40`): what only a browser shows of the shared frame and the pages.

The browser, the app in-process and the checks every page passes (the edge's CSP, no sideways scroll,
axe) are `test_search_pages_in_chromium.py`'s. The landscape pages are the synthetic caselist's, as
`debate_core` writes its report: its tables are wider than a phone. Everything on the pages is made up.

Marked `slow`, as that file is.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest
from playwright.sync_api import Browser, sync_playwright

from .test_search_pages_in_chromium import VIEWPORTS, Pilot

pytestmark = pytest.mark.slow

CORE_GOLDEN: Final = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "landscape" / "golden"
REPORT: Final = "/landscape/synthpolicy26"
LANDSCAPE_PAGES: Final = (
    "/landscape",
    REPORT,
    REPORT + "/report/negative",
    REPORT + "/schools",
    REPORT + "/schools/birchmoor",
    REPORT + "/schools/birchmoor/qq",
    REPORT + "/positions/spending-da",
)
PHONE: Final = VIEWPORTS["phone 390x844"]


@pytest.fixture(scope="module")
def chromium() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        launched = playwright.chromium.launch(channel="chromium")
        yield launched
        launched.close()


@pytest.fixture
def landscape(make_landscape_world: Any, landscape_store: Any) -> Iterator[Any]:
    """The landscape pages over the synthetic caselist's golden bundle."""
    made = make_landscape_world(
        landscape_objects=landscape_store(
            {
                f"reports/landscape/synthpolicy26/2026-09-15/{name}": (CORE_GOLDEN / name).read_bytes()
                for name in ("report.md", "schools.md")
            }
        )
    )
    yield made
    made.services.search_index.close()


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_every_landscape_page_fits_the_screen_and_is_axe_clean(
    landscape: Any, chromium: Browser, viewport: str
) -> None:
    pilot = Pilot(landscape, chromium, VIEWPORTS[viewport])
    pilot.sign_in_as_student()
    try:
        for path in LANDSCAPE_PAGES:
            answer = pilot.page.goto(pilot.origin + path)
            assert answer is not None and answer.status == 200, path
            pilot.check_page()
        assert pilot.foreign == []
    finally:
        pilot.close()
