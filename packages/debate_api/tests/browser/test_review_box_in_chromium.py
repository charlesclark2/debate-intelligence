"""The box that asks a debater to review the site, in Chromium (`v1-e42-t32` ac2): the keyboard, Escape, the
focus, and a browser without JavaScript.

The browser, the app in-process and the checks every page passes are `test_search_pages_in_chromium.py`'s.
Everything on the pages is made up. Marked `slow`, as that file is.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any, Final

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

from ..test_reviews import THANKS, Site
from .test_search_pages_in_chromium import VIEWPORTS, Pilot

pytestmark = pytest.mark.slow

CHROMEBOOK: Final = VIEWPORTS["chromebook 1366x768"]
FOCUSED: Final = "document.activeElement === document.body ? '' : document.activeElement.id"


@pytest.fixture(scope="module")
def chromium() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        launched = playwright.chromium.launch(channel="chromium")
        yield launched
        launched.close()


@pytest.fixture
def opened(every_surface_world: Any, chromium: Browser) -> Iterator[Callable[..., tuple[Site, Pilot]]]:
    """Open the search page as a debater who is asked on it."""
    made = list[Pilot]()

    def open_page(path: str = "/", **context: Any) -> tuple[Site, Pilot]:
        site = Site(every_surface_world)
        pilot = Pilot(every_surface_world, chromium, CHROMEBOOK | context)
        made.append(pilot)
        pilot.sign_in_as_student()
        site.has_used_it()
        pilot.page.goto(pilot.origin + path)
        expect(box(pilot.page)).to_be_visible()
        return site, pilot

    yield open_page
    for pilot in made:
        pilot.close()


def box(page: Page) -> Any:
    return page.get_by_role("region", name="How is this site working for you?")


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_a_debater_answers_by_keyboard_alone_and_the_box_never_takes_the_focus(
    opened: Callable[..., tuple[Site, Pilot]], viewport: str
) -> None:
    site, pilot = opened("/search?q=zephyr", **VIEWPORTS[viewport])
    page = pilot.page
    assert page.evaluate(FOCUSED) == ""
    assert page.evaluate("window.scrollY") == 0
    pilot.check_page()

    pilot.tab_to("#helped-a-lot")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Tab")
    page.keyboard.type("A dark page")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")

    expect(page.get_by_text(THANKS)).to_be_visible()
    expect(box(page)).to_be_hidden()
    assert page.evaluate(FOCUSED) == ""
    [kept] = site.reviews.kept.values()
    assert (kept.helped.words, kept.words) == ("Some", "A dark page")
    pilot.check_page()
    page.reload()
    assert page.locator("[data-tub-review]").count() == 0


@pytest.mark.parametrize("where", ["nothing focused", "in the box", "the button"])
def test_escape_is_not_now_and_the_page_stays_where_it_was(
    opened: Callable[..., tuple[Site, Pilot]], where: str
) -> None:
    site, pilot = opened()
    page = pilot.page
    if where == "in the box":
        pilot.tab_to("#review-words")
        page.keyboard.type("half a sentence")
    with page.expect_request("**/review/not-now") as asked:
        if where == "the button":
            pilot.tab_to("button[form=review-not-now]")
            page.keyboard.press("Enter")
        else:
            page.keyboard.press("Escape")

    expect(box(page)).to_be_hidden()
    assert asked.value.response() is not None
    assert (page.url, asked.value.method) == (pilot.origin + "/", "POST")
    assert site.reviews.calls[-1] == "not_now"
    page.keyboard.press("Escape")
    assert site.reviews.calls.count("not_now") == 1
    assert site.reviews.kept == {}


def test_escape_in_the_search_field_or_while_a_review_is_sent_leaves_the_box(
    opened: Callable[..., tuple[Site, Pilot]],
) -> None:
    site, pilot = opened()
    page = pilot.page
    page.locator("#q").focus()
    page.keyboard.press("Escape")
    expect(box(page)).to_be_visible()

    page.get_by_role("radio", name="Some").check()
    page.evaluate(
        """() => {
            const fetch = window.fetch;
            window.fetch = (...all) =>
                new Promise((done) => { window.__answer = () => done(fetch(...all)); });
        }"""
    )
    site.reviews.failing = {"send"}
    page.get_by_role("button", name="Send").click()
    page.keyboard.press("Escape")
    expect(box(page)).to_be_visible()
    page.evaluate("window.__answer()")
    expect(box(page).get_by_text("Your review wasn't sent. Try again in a minute.")).to_be_visible()
    assert "not_now" not in site.reviews.calls


@pytest.mark.parametrize("press", ["Send", "Not now"])
def test_without_javascript_the_box_is_answered_or_refused(
    opened: Callable[..., tuple[Site, Pilot]], press: str
) -> None:
    site, pilot = opened(java_script_enabled=False)
    page = pilot.page
    expect(page.get_by_label("What should we fix or add first? (optional)")).to_be_hidden()
    if press == "Send":
        page.get_by_role("radio", name="Not at all").check()
    path = "/review" if press == "Send" else "/review/not-now"
    with page.expect_response(f"**{path}?*") as answer:
        page.get_by_role("button", name=press).click()

    # The browser follows a redirect past this harness, so where it goes is opened here.
    assert answer.value.status == 303
    after = pilot.context.new_page()
    after.goto(pilot.origin + answer.value.headers["location"])
    if press == "Send":
        expect(after.get_by_text(THANKS)).to_be_visible()
        assert [one.helped.words for one in site.reviews.kept.values()] == ["Not at all"]
    else:
        assert (site.reviews.calls[-1], site.reviews.kept) == ("not_now", {})
    after.goto(pilot.origin + "/")
    assert after.locator("[data-tub-review]").count() == 0
