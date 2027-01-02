"""The tub's look in Chromium (`v1-e39-t40`): what only a browser shows of the shared frame and the pages.

The browser, the app in-process and the checks every page passes (the edge's CSP, no sideways scroll,
axe) are `test_search_pages_in_chromium.py`'s. The landscape pages are the synthetic caselist's, as
`debate_core` writes its report: its tables are wider than a phone. Everything on the pages is made up.

Marked `slow`, as that file is.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from importlib.resources import files
from itertools import pairwise
from pathlib import Path
from typing import Any, Final

import pytest
from playwright.sync_api import Browser, Page, Playwright, expect, sync_playwright

from debate_api.cookies import ENROLMENT_COOKIE
from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.ports.cut_jobs import CutCreation
from debate_core.application.tub.usage import UsageCount
from debate_core.evidence.card_types import CardType
from debate_core.retrieval.passage_check import MissingCount, PassageCounts, TextKind
from debate_core.testing.contracts.cut_job_store import ROOMY_CAPS, a_cut_job
from debate_core.testing.contracts.reviews import a_review

from ..test_cut_job_routes import TOPICS, OpenCutting
from ..test_cut_page import card_of, finished
from ..test_feature_requests import take_requests_in
from ..test_landscape_pages_split_positions import BUNDLE, POSITION, many_schools
from ..test_landscape_pages_split_positions import Position as MadeUpPosition
from ..test_reviews import ask_for_reviews_in
from ..test_usage_counts import count_use_of
from .test_search_pages_in_chromium import VIEWPORTS, Pilot

pytestmark = pytest.mark.slow

CORE_GOLDEN: Final = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "landscape" / "golden"
REPORT: Final = "/landscape/synthpolicy26"
LANDSCAPE_PAGES: Final = (
    "/landscape",
    REPORT,
    REPORT + "/report/negative",
    REPORT + "/report/negative/spending-da",
    REPORT + "/schools",
    REPORT + "/schools/birchmoor",
    REPORT + "/schools/birchmoor/qq",
    REPORT + "/positions/spending-da",
)
PHONE: Final = VIEWPORTS["phone 390x844"]


@pytest.fixture(scope="module")
def playwright() -> Iterator[Playwright]:
    with sync_playwright() as started:
        yield started


@pytest.fixture(scope="module")
def chromium(playwright: Playwright) -> Iterator[Browser]:
    launched = playwright.chromium.launch(channel="chromium")
    yield launched
    launched.close()


def eventually(page: Page, true: str) -> None:
    """Wait for a scroll to happen: `wait_for_function` evaluates a string, which the edge's CSP refuses."""
    for _ in range(40):
        if page.evaluate(true):
            return
        page.wait_for_timeout(50)
    raise AssertionError(f"never true: {true}")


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


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_an_argument_is_reached_from_its_list_and_how_it_was_counted_opened_by_keyboard(
    landscape: Any, chromium: Browser, viewport: str
) -> None:
    """`v1-e39-t43`: the whole row is the link, and the counts are shown by a key and by a link to them."""
    pilot = Pilot(landscape, chromium, VIEWPORTS[viewport])
    pilot.sign_in_as_student()
    page = pilot.page
    try:
        page.goto(pilot.origin + REPORT + "/report/negative")
        row = page.locator(".argument-list a", has_text="Spending DA")
        box, item = row.bounding_box(), row.locator("xpath=..").bounding_box()
        assert box is not None and box == item and box["height"] >= 44
        pilot.tab_to(".argument-list a")
        page.keyboard.press("Enter")
        page.wait_for_url(f"{pilot.origin}{REPORT}/report/negative/spending-da")
        pilot.tab_to("main summary")
        page.keyboard.press("Enter")
        expect(page.locator(".counted table")).to_be_visible()
        pilot.check_page()
        if VIEWPORTS[viewport] == PHONE:
            pilot.tab_to(".counted table")  # Eight columns scroll there, so a key must reach them.
        # An old link to a section that is now closed on its list lands on it, open.
        page.goto(f"{pilot.origin}{REPORT}/report/negative#counterplan-texts")
        expect(page.locator("#counterplan-texts")).to_be_in_viewport()
        pilot.check_page()
    finally:
        pilot.close()


def test_a_table_wider_than_a_phone_is_reached_and_scrolled_by_keyboard(
    landscape: Any, chromium: Browser
) -> None:
    pilot = Pilot(landscape, chromium, PHONE)
    pilot.sign_in_as_student()
    page = pilot.page
    try:
        page.goto(pilot.origin + REPORT + "/report/affirmative/costs-advantage")
        pilot.tab_to(".landscape-body table")
        focused = "document.activeElement"
        assert page.evaluate(f"{focused}.scrollWidth > {focused}.clientWidth") is True
        page.keyboard.press("ArrowRight")
        eventually(page, f"{focused}.scrollLeft > 0")
        # A table that fits is no stop of its own.
        fits = "Array.from(document.querySelectorAll('.landscape-body table:not([tabindex])'))"
        assert page.evaluate(
            f"{fits}.length > 0 && {fits}.every((one) => one.scrollWidth <= one.clientWidth)"
        )
    finally:
        pilot.close()


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_a_middle_page_of_a_long_position_is_axe_clean_and_turned_by_keyboard(
    make_landscape_world: Any, landscape_store: Any, chromium: Browser, viewport: str
) -> None:
    """`v1-e32-t71`: the links above the table and below it, as a browser and a screen reader have them."""
    view = MadeUpPosition(many_schools(900)).view.encode()
    world = make_landscape_world(
        landscape_objects=landscape_store(
            {f"{BUNDLE}/report.md": b"# Argument landscape\n", f"{BUNDLE}/schools.md": view}
        )
    )
    pilot = Pilot(world, chromium, VIEWPORTS[viewport])
    pilot.sign_in_as_student()
    page = pilot.page
    try:
        page.goto(f"{pilot.origin}{POSITION}/2")
        pilot.check_page()
        expect(page.get_by_role("heading", level=1, name="invented-da")).to_be_visible()
        expect(page.get_by_text("Page 2 of 3.", exact=True)).to_be_visible()
        above = page.get_by_role("navigation", name="Pages of invented-da", exact=True)
        below = page.get_by_role("navigation", name="Pages of invented-da, below its table", exact=True)
        for links in above, below:
            expect(links.get_by_role("link")).to_have_text(["Previous: page 1 of 3", "Next: page 3 of 3"])

        pilot.tab_to("main a[rel=next]")
        page.keyboard.press("Enter")
        page.wait_for_url(f"{pilot.origin}{POSITION}/3")
        pilot.tab_to("main a[rel=prev]")
        page.keyboard.press("Enter")
        page.wait_for_url(f"{pilot.origin}{POSITION}/2")
        below.get_by_role("link", name="Previous: page 1 of 3").focus()
        page.keyboard.press("Enter")
        page.wait_for_url(f"{pilot.origin}{POSITION}")
        assert pilot.foreign == []
    finally:
        pilot.close()
        world.services.search_index.close()


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_an_earlier_topics_part_reads_from_the_line_that_it_has_ended_down_to_its_text(
    make_landscape_world: Any,
    landscape_store: Any,
    earlier_topic_files: Any,
    chromium: Browser,
    viewport: str,
) -> None:
    """`v1-e39-t39`: on a wide screen the line took a row of the part's grid, and the heading fell below the
    text. Tides' part is one that cannot be cut into arguments, so its sections are beside it."""
    world = make_landscape_world(landscape_objects=landscape_store(earlier_topic_files()))
    pilot = Pilot(world, chromium, VIEWPORTS[viewport])
    pilot.sign_in_as_student()
    tops = """() => [".notice", ".back-link", ".landscape-parts", "h1", ".landscape-body"]
        .map((one) => document.querySelector("main > " + one).getBoundingClientRect().top)"""
    try:
        pilot.page.goto(f"{pilot.origin}/landscape/synthld26/topics/ld-2026-sep-oct-tides/report/affirmative")
        pilot.check_page()
        found = pilot.page.evaluate(tops)
        assert found == sorted(set(found))
    finally:
        pilot.close()
        world.services.search_index.close()


def test_a_date_in_a_table_stays_on_one_line_on_a_chromebook(landscape: Any, chromium: Browser) -> None:
    """Chrome breaks a date after a hyphen when a table is short of room."""
    lines = """() => Array.from(document.querySelectorAll(".landscape-body td"))
        .filter((cell) => /^\\d{4}-\\d\\d-\\d\\d$/.test(cell.textContent.trim()))
        .map((cell) => {
            const words = document.createRange();
            words.selectNodeContents(cell);
            return new Set(Array.from(words.getClientRects(), (box) => box.top)).size;
        })"""
    for viewport in ("chromebook 1366x768", "chromebook 1280x800"):
        pilot = Pilot(landscape, chromium, VIEWPORTS[viewport])
        pilot.sign_in_as_student()
        pilot.page.goto(pilot.origin + REPORT + "/report/affirmative/costs-advantage")
        pilot.page.locator("main summary").click()
        found = pilot.page.evaluate(lines)
        scrolls = "Array.from(document.querySelectorAll('.landscape-body table'), (one) => one.tabIndex)"
        stops = pilot.page.evaluate(scrolls)
        pilot.close()
        assert found == [1], viewport
        assert set(stops) == {-1}, "no table is made to scroll for it"


# ------------------------------------------------------------------------------------------------
# The cut pages, and the pages with little on them
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_the_cut_account_and_sign_in_pages_fit_the_screen_with_room_around_their_fields(
    auth_world: Any, chromium: Browser, viewport: str
) -> None:
    world = auth_world
    counts = count_use_of(world)
    counts.signed_in("subject-9", "w" * 60, world.clock().date())
    counts.count_month(world.clock().date(), UsageCount.SEARCHES, 12_345)
    requests = take_requests_in(world)
    reviews, _ = ask_for_reviews_in(world)
    cutting = OpenCutting(world)
    pilot = Pilot(world, chromium, VIEWPORTS[viewport])
    pilot.sign_in_as_student("debater.one", "card-cutting")
    page = pilot.page

    def look(path: str, status: int = 200) -> None:
        answer = page.goto(pilot.origin + path)
        assert answer is not None and answer.status == status, path
        pilot.check_page()

    def boxes(selector: str) -> list[dict[str, float]]:
        return page.locator(selector).evaluate_all("(all) => all.map((one) => one.getBoundingClientRect())")

    def fields_have_room(forms: int) -> None:
        """No control of a form is nearer another than half a rem, nor a form nearer the next than one."""
        selector = "main form input:not([type=hidden]), main form button"
        found = boxes(selector)
        for one in found:
            for other in found:
                across = max(one["left"] - other["right"], other["left"] - one["right"])
                down = max(one["top"] - other["bottom"], other["top"] - one["bottom"])
                assert one == other or max(across, down) >= 8, (page.url, one, other)
        around = boxes("main form")
        assert len(around) == forms
        assert all(after["top"] - before["bottom"] >= 16 for before, after in pairwise(around)), page.url

    try:
        lacking = PassageCounts((MissingCount(TextKind.HEADING, 1, 30),), may_be_only_an_abstract=True)
        look(finished(cutting, card_of(900), passage=lacking, every_word_underlined=True))
        warnings = boxes(".cut-warning:has(~ .card-actions)")
        assert len(warnings) == 4
        assert all(after["top"] - before["bottom"] >= 8 for before, after in pairwise(warnings))
        job_id = cutting.submitted(cutting.student("debater.one"), token="synthetic-token-0002")
        cutting.end(job_id, card=card_of(900), passage=lacking, joins_distant_parts=True)
        look(f"/cut/{job_id}")
        above, text = boxes(":has(+ .card-text)")[0], boxes(".card-text")[0]
        assert page.locator(".card-actions").count() == 0
        assert text["top"] - above["bottom"] >= 8, "the card does not touch the line above it"

        cutting.choices = CutChoices(
            topics=TOPICS, card_types=(CardType.LINK, CardType.IMPACT), sent_to=ModelCompany.ANTHROPIC
        )
        look("/cut")
        page.get_by_role("radio", name="Impact").check()
        pilot.check_page()
        link, impact = boxes(".cut-type")
        assert (link["top"] == impact["top"]) is not viewport.startswith("phone"), "two columns, or one"
        # The chosen type's edge is thicker, so it is not told from the others by a color alone.
        shadows = page.locator(".cut-type").evaluate_all(
            "(all) => all.map((one) => getComputedStyle(one).boxShadow)"
        )
        assert shadows[0] == "none" and shadows[1].endswith("0px 0px 0px 1px inset")

        account = world.login.accounts["debater.one"]
        look("/account")
        fields_have_room(1)
        account.email = "debater@example.test"
        look("/account")
        fields_have_room(3)
        look("/coach", 403)
        look("/landscape/none26", 404)
        look("/feature-request")
        page.get_by_label("What would you like this site to do?").fill("w" * 300 + "\nand a second line")
        page.get_by_role("button", name="Send to your coach").click()
        page.wait_for_url(pilot.origin + "/feature-request/sent")
        pilot.check_page()

        pilot.context.clear_cookies()
        pilot.sign_in_as_student("coach.one", "coach")
        look("/coach")
        long_link = "https://example.org/" + "a" * 300
        cutting.jobs.jobs[job_id] = replace(
            cutting.jobs.jobs[job_id], link=long_link, removed_at=world.clock()
        )
        named = a_cut_job("e" * 32, owner="subject-9", username="w" * 60, created_at=world.clock())
        assert cutting.jobs.create(named, caps=ROOMY_CAPS) == CutCreation()
        look("/coach/cuts")
        assert page.locator(".debaters tbody tr").count() == 2
        look("/coach/requests")
        page.get_by_role("button", name="Mark as done").click()
        expect(page.get_by_text("Done", exact=True)).to_be_visible()
        pilot.check_page()
        page.once("dialog", lambda asked: asked.accept())
        page.get_by_role("button", name="Delete").click()
        expect(page.get_by_text("No requests yet.")).to_be_visible()
        assert requests.kept == {}
        review = replace(a_review(1, sent_at=world.clock()), username="w" * 60, words="w" * 300)
        reviews.kept[review.key] = review
        look("/coach/requests")
        page.once("dialog", lambda asked: asked.accept())
        page.get_by_role("button", name="Delete").click()
        expect(page.get_by_text("No reviews yet.")).to_be_visible()
        assert reviews.kept == {}
        # From the landing page to a page and back up, by keyboard alone (v1-e42-t28, t29 and t30).
        look("/coach")
        for path in ("/coach/spending", "/coach", "/coach/usage", "/coach"):
            pilot.tab_to(f'main a[href="{path}"]')
            page.keyboard.press("Enter")
            page.wait_for_url(pilot.origin + path)
            pilot.check_page()
            if path != "/coach":
                assert page.locator(".debaters tbody tr").count() == 2
        theirs = f"/coach/debaters/{cutting.jobs.jobs[job_id].owner}"
        for path in ("/coach/cuts", theirs, f"/coach/cuts/{job_id}", theirs, "/coach/cuts", "/coach"):
            pilot.tab_to(f'main a[href="{path}"]')
            page.keyboard.press("Enter")
            page.wait_for_url(pilot.origin + path)
            pilot.check_page()
            if path == theirs:
                assert page.locator(".cut-mark").count() == 2

        pilot.context.clear_cookies()
        look("/signed-out")
        look("/auth/callback?code=made-up&state=made-up", 400)

        world.login.add_account("new.debater", "student", has_authenticator=False)
        signing_in = world.new_browser()
        world.sign_in("new.debater", browser=signing_in)
        enrolment = signing_in.cookies.get(ENROLMENT_COOKIE)
        pilot.context.add_cookies(
            [{"name": ENROLMENT_COOKIE, "value": enrolment, "url": pilot.origin + "/", "secure": True}]
        )
        look("/account/authenticator")
        fields_have_room(1)
        # On a screen narrower than the code, it is made smaller and not cut.
        page.set_viewport_size({"width": 320, "height": 640})
        pilot.check_page()
        (picture,), (code,) = boxes("figure svg"), boxes("figure svg path")
        assert picture["left"] < code["left"] and code["right"] < picture["right"] <= 320
    finally:
        pilot.close()


# ------------------------------------------------------------------------------------------------
# The column from 64rem, the bar below it
# ------------------------------------------------------------------------------------------------

SCROLL_BARS: Final = """
(() => {
  const sheet = new CSSStyleSheet();
  sheet.replaceSync("::-webkit-scrollbar { width: 15px; height: 15px; }");
  document.adoptedStyleSheets = [sheet];
})();
"""
"""Scroll bars that take room, as on Windows and a Chromebook with a mouse; macOS and headless hide them."""


def signed_in(world: Any, browser: Browser, width: int, height: int, *, coach: bool = False) -> Pilot:
    pilot = Pilot(world, browser, {"viewport": {"width": width, "height": height}})
    pilot.sign_in_as_student("coach.one" if coach else "debater.one", *(["coach"] if coach else []))
    return pilot


def test_no_page_scrolls_sideways_beside_a_scroll_bar_or_on_either_side_of_64rem(
    every_surface_world: Any,
    playwright: Playwright,
) -> None:
    world = every_surface_world
    paths = ("/", "/search?q=zephyr", world.card_path("featured"), "/landscape/synthpolicy26/schools")
    browser = playwright.chromium.launch(channel="chromium", ignore_default_args=["--hide-scrollbars"])
    for width, column in ((1366, True), (1280, True), (1024, True), (1023, False), (390, False)):
        pilot = signed_in(world, browser, width, 500)
        pilot.context.add_init_script(SCROLL_BARS)
        for path in paths:
            pilot.page.goto(pilot.origin + path)
            pilot.check_page()
            header = pilot.page.locator(".site-header").bounding_box()
            main = pilot.page.locator("main").bounding_box()
            assert header is not None and main is not None
            if column:
                assert (header["x"], header["width"], main["x"]) == (0, 224, 224), (width, path)
            else:
                assert main["x"] == 0 and main["y"] >= header["y"] + header["height"], (width, path)
        taken = pilot.page.evaluate("window.innerWidth - document.documentElement.clientWidth")
        assert taken == 15, "the page has a scroll bar that takes room"
        pilot.close()
    browser.close()


def test_a_short_wide_screen_reaches_every_menu_link_and_sign_out(landscape: Any, chromium: Browser) -> None:
    """The column stays in view, so what does not fit it scrolls inside it: by keyboard and by wheel."""
    pilot = signed_in(landscape, chromium, 1024, 400, coach=True)
    page = pilot.page
    try:
        page.goto(pilot.origin + REPORT + "/report/negative")
        page.evaluate("window.scrollTo(0, 600)")
        assert page.locator(".bar").bounding_box() == {"x": 0, "y": 0, "width": 224, "height": 400}
        assert page.locator(".site-header li").count() == 5
        whole = """(one) => {
            const box = one.getBoundingClientRect();
            return box.top >= 0 && box.bottom <= window.innerHeight;
        }"""
        out = page.locator(".site-header button")
        assert out.evaluate(whole) is False, "the menu is taller than the screen, or this shows nothing"

        page.mouse.move(100, 200)
        page.mouse.wheel(0, 400)
        eventually(
            page,
            "document.querySelector('.site-header button').getBoundingClientRect().bottom <= innerHeight",
        )
        assert out.evaluate(whole) is True
        assert page.evaluate("window.scrollY") == 600, "the column scrolled, not the page"

        page.locator(".site-name a").focus()
        for reached in ("Search", "Landscape", "Your account", "Coach", "Team website", "Sign out"):
            page.keyboard.press("Tab")
            focused = page.locator(":focus")
            expect(focused).to_have_text(reached)
            assert focused.evaluate(whole) is True, reached
            # The ring is the light blue on navy, 6.51 to 1.
            assert focused.evaluate("(one) => getComputedStyle(one).outlineColor") == "rgb(185, 180, 232)"
        pilot.check_page()
    finally:
        pilot.close()


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_the_cart_sits_at_the_top_of_the_pages_own_column(
    every_surface_world: Any, chromium: Browser, viewport: str
) -> None:
    pilot = Pilot(every_surface_world, chromium, VIEWPORTS[viewport])
    pilot.sign_in_as_student()
    page = pilot.page
    try:
        page.goto(pilot.origin + every_surface_world.card_path("download"))
        page.get_by_role("button", name="Add to cart").click()
        header, cart, main = (
            page.locator(one).bounding_box() for one in (".site-header", "[data-tub-cart]", "main")
        )
        assert header is not None and cart is not None and main is not None
        assert cart["x"] == main["x"] and cart["y"] + cart["height"] == main["y"]
        if viewport.startswith("phone"):
            assert cart["y"] == header["y"] + header["height"]
        else:
            assert (cart["x"], cart["y"]) == (224, 0)
        pilot.check_page()
    finally:
        pilot.close()


def test_a_browser_reads_the_same_rules_in_the_stylesheet_as_served_and_as_written(
    auth_world: Any, chromium: Browser
) -> None:
    """The half of `test_tub_look.py`'s comparison only a browser can make: no space a rule needs is gone."""
    page = chromium.new_page()
    rules = """(css) => {
        const sheet = new CSSStyleSheet();
        sheet.replaceSync(css);
        return Array.from(sheet.cssRules, (rule) => rule.cssText);
    }"""
    written = page.evaluate(rules, files("debate_api").joinpath("static", "app.css").read_text())
    served = page.evaluate(rules, auth_world.app.state.pilot.app_stylesheet.content.decode())
    page.close()

    assert len(written) > 150 and served == written
