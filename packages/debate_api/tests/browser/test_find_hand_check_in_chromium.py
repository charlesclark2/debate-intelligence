"""The hand check's page in Chromium, served as its command serves it, with made-up pages (v1-e43-t02).

It lives here for the reason the grading page's test does: the slow job installs Chromium for this folder
alone. Nothing but this Mac's own address is asked for.

Marked `slow`: browser suites run outside the PR path (working agreement 1).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Browser, Page, Route, sync_playwright
from tests.evals.find_set.find_run import Outcome
from tests.evals.find_set.hand_check import QUESTION, HandCheck, serve
from tests.evals.find_set.private_folder import PrivateFolder

from debate_core.application.find_stages import FindLine

pytestmark = [pytest.mark.slow, pytest.mark.enable_socket]


def made_up_check(folder: Path) -> HandCheck:
    articles = tuple(
        {
            "stage": "paywall",
            "key": f"made-up-{n}",
            "title": f"Made-up page {n}",
            "url": f"https://made-up-{n}.example/",
        }
        for n in range(1, 4)
    )
    outcome = Outcome.model_construct(
        number=1, event="LD", line=FindLine.model_construct(), articles=articles
    )
    return HandCheck(PrivateFolder(folder), {1: outcome}, b"s" * 32)


def sitting(browser: Browser, check: HandCheck, does: Callable[[Page], None], *, finishes: bool) -> None:
    """One paste of the block: the command in a thread, and a window that keeps nothing once it closes."""
    address: list[str] = []
    opened = threading.Event()

    def open_window(at: str) -> None:
        address.append(at)
        opened.set()

    command = threading.Thread(target=serve, args=(check, open_window), daemon=True)
    command.start()
    assert opened.wait(10)
    context = browser.new_context()
    page = context.new_page()
    errors: list[Any] = []
    page.on("pageerror", lambda error: errors.append(error))
    page.goto(address[0])
    does(page)
    context.close()
    assert not errors
    command.join(10 if finishes else 0)
    assert command.is_alive() is not finishes


def test_closing_the_window_loses_no_answer_and_finish_ends_the_command(tmp_path: Path) -> None:
    def status(page: Page) -> str:
        return page.locator("#done").inner_text()

    def answer(page: Page, place: int, words: str) -> None:
        page.locator("li").nth(place).get_by_label(words, exact=True).check()

    def first(page: Page) -> None:
        assert status(page) == "0 of 3 answered"
        assert page.locator("legend").all_inner_texts() == [QUESTION] * 3
        link = page.locator("li a").first
        assert (link.get_attribute("target"), link.get_attribute("rel")) == ("_blank", "noopener noreferrer")
        root = page.url.split("/", 3)[:3]
        assert page.request.get("/".join(root) + "/").status == 404, (
            "only the address that was opened has the page"
        )
        assert page.request.get(page.url, headers={"Host": "made-up.example"}).status == 404
        assert not [one for one in Axe().run(page).response["violations"]]
        answer(page, 0, "Yes")
        answer(page, 1, "The page is gone")
        page.get_by_text("2 of 3 answered").wait_for()
        assert page.locator("#finish").is_hidden()

    def second(page: Page) -> None:
        assert status(page) == "2 of 3 answered", "the window was closed, and a new one has the answers"
        assert page.locator("li").first.get_by_label("Yes", exact=True).is_checked()
        fails: list[Callable[[Route], None]] = [
            lambda route: route.abort(),
            lambda route: route.fulfill(status=400),
        ]
        for words, failure in zip(("No", "Yes"), fails, strict=True):
            page.route("**/answer", failure)
            page.locator("li").nth(2).get_by_label(words, exact=True).click()
            page.locator("li").nth(2).locator("input:checked").wait_for(state="detached")
            page.get_by_text("That answer was not kept.").wait_for()
            assert status(page) == "2 of 3 answered"
            page.unroute("**/answer")
        answer(page, 2, "No")
        page.get_by_role("button", name="Finish").click()
        page.get_by_text("Every answer is kept.").wait_for()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium")
        sitting(browser, made_up_check(tmp_path), first, finishes=False)
        sitting(browser, made_up_check(tmp_path), second, finishes=True)
        browser.close()

    assert sorted(made_up_check(tmp_path).given().values()) == ["gone", "no", "yes"]
