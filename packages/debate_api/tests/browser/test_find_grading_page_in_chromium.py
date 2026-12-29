"""The find test set's grading page in Chromium, opened from the disk, with made-up rows (v1-e43-t01).

It lives here, not beside the page in `tests/evals/find_set/`, because the slow job installs Chromium for this
folder alone (`scripts/ci_slow_tests.py`). Every step is a key press; the browser is offline throughout, and
any request but the page's own file is a failure.

Marked `slow`: browser suites run outside the PR path (working agreement 1).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import BrowserContext, Page, Playwright, sync_playwright
from tests.evals.find_set import grading_page
from tests.evals.find_set.grading_page import made_up_pool, page_for

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def playwright() -> Iterator[Playwright]:
    with sync_playwright() as started:
        yield started


@pytest.fixture
def page_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The made-up page, with room for one row fewer than it can come to."""
    monkeypatch.setattr(grading_page, "MOST_ROWS", 17)
    file = tmp_path / "grading-page.html"
    file.write_text(page_for(made_up_pool(), graded={}, typed={}, made_up=True)[1], encoding="utf-8")
    return file


class Sitting:
    """One window of the coach's browser on the page."""

    def __init__(self, context: BrowserContext, file: Path) -> None:
        self.asked: list[str] = []
        self.errors: list[str] = []
        self.page: Page = context.new_page()
        self.page.on("request", lambda request: self.asked.append(request.url))
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        # Playwright turns its hold on file choosers off with the last listener, and on again too late.
        self.page.on("filechooser", lambda _: None)
        self.page.goto(file.as_uri())

    def press(self, *keys: str) -> None:
        for key in keys:
            self.page.keyboard.press(key)

    def text(self, selector: str = "#step") -> str:
        return self.page.locator(selector).inner_text()

    def save(self) -> tuple[str, dict[str, Any]]:
        with self.page.expect_download() as waiting:
            self.press("s")
        return waiting.value.suggested_filename, json.loads(waiting.value.path().read_text())


@contextmanager
def browser_of(playwright: Playwright, profile: Path) -> Iterator[BrowserContext]:
    """The coach's browser, with its own folder: what it keeps is there the next time it is opened."""
    context = playwright.chromium.launch_persistent_context(str(profile), channel="chromium", offline=True)
    try:
        yield context
    finally:
        context.close()


def test_a_sitting_with_the_keyboard_alone_that_is_closed_in_the_middle(
    playwright: Playwright, page_file: Path, tmp_path: Path
) -> None:
    """Three sentences: five rows in round one and three in round two; five; and three, with two more once
    one of the three is a 2 or a 3, when round two gives up its last row to stay within the page's 17. A
    made-up profile folder stands for the coach's browser."""
    with browser_of(playwright, tmp_path / "profile") as context:
        one = Sitting(context, page_file)
        assert one.text("#done") == "Made-up rows, to try the page. 0 of 16 rows graded"
        assert "Which type of card" in one.text()
        one.press("2")
        title = one.text("h2")
        one.press("3")
        assert one.text("h2") != title, "a grade goes on to the next row"
        one.press("b")
        assert one.text("h2") == title and one.page.locator('[aria-pressed="true"]').inner_text().startswith(
            "3"
        )
        one.press("1", "2")
        assert one.text("#done").endswith("2 of 16 rows graded")
        assert not one.errors

    with browser_of(playwright, tmp_path / "profile") as context:
        again = Sitting(context, page_file)
        assert again.text("#done").endswith("2 of 16 rows graded"), "closing the window lost nothing"
        again.press("0", "0", "0")
        assert "Your grades for this sentence" in again.text()
        again.press("ArrowDown", "3", "Enter")
        assert "Sentence 2 of 3" in again.text()
        again.press("7", "0", "0", "0", "0", "0", "Enter")
        again.press("1", "0", "0")
        assert again.text("#done").endswith("12 of 16 rows graded")
        again.press("2")
        assert again.text("#done").endswith("13 of 17 rows graded"), "a 2 brings the sentence's other rows"
        again.press("1", "1", "Enter")
        assert "Round one is done" in again.text()
        name, half = again.save()
        again.press("Enter", "0", "0", "Enter")
        assert "Every row is graded" in again.text()
        _, whole = again.save()

        assert name.startswith("try-out-grades-") and name.endswith(".json")
        assert (len(half["grades"]), len(whole["grades"])) == (15, 17)
        assert whole["card_types"] == {"1": "link", "2": "none", "3": "uniqueness"}
        first = {
            row["place"]: whole["grades"].get(row["id"])
            for row in made_up_pool()["rows"]
            if row["number"] == 1
        }
        assert sorted(first[place] for place in range(1, 8)) == [0, 0, 0, 0, 0, 1, 3]
        assert first[8] is None, "the row cut is the one lowest in today's ranking"
        assert not again.errors
        assert {url for url in again.asked if not url.startswith("blob:")} == {page_file.as_uri()}


def test_a_saved_file_brings_the_sitting_to_a_browser_that_never_had_it(
    playwright: Playwright, page_file: Path, tmp_path: Path
) -> None:
    with browser_of(playwright, tmp_path / "first") as context:
        first = Sitting(context, page_file)
        first.press("1", "3", "0")
        _, saved = first.save()
    file = tmp_path / "saved.json"
    file.write_text(json.dumps(saved))
    other = tmp_path / "other.json"
    other.write_text(json.dumps({**saved, "page": "another"}))

    with browser_of(playwright, tmp_path / "second") as context:
        second = Sitting(context, page_file)
        for given, said, done in (
            (other, "from another page", "0 of 16"),
            (file, "Loaded 2 grades", "2 of 16"),
        ):
            with second.page.expect_file_chooser() as choosing:
                second.press("l")
            choosing.value.set_files(given)
            second.page.get_by_text(said).wait_for()
            assert done in second.text("#done")
        assert second.save()[1]["grades"] == saved["grades"]


def test_long_passages_open_with_a_key_and_the_page_warns_when_nothing_is_kept(
    playwright: Playwright, page_file: Path, tmp_path: Path
) -> None:
    with browser_of(playwright, tmp_path / "profile") as context:
        context.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw 1; } })")
        one = Sitting(context, page_file)
        assert "Press S to save a file before you close this window" in one.text("#warn")
        one.press("1")
        while "show the rest" not in one.text():
            one.press("0")
        assert len(one.text("#snippet").split()) == 61
        one.press("o")
        assert len(one.text("#snippet").split()) == 156
        one.press("Control+3", "Meta+3")
        assert "show less" in one.text(), "a browser shortcut grades nothing"
        assert Axe().run(one.page).violations_count == 0
